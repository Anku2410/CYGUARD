import re
from src.schemas import AnalysisInput,AnalysisResult,SourceType
from src.exceptions import InvalidInputError,InvalidURLError,CYGUARDError
from src.preprocessing.normalizer import normalize_text,extract_urls,deobfuscation_score,NormalizationReport
from src.qr.qr_decoder import decode_qr_base64
from src.text.cognitive import cognitive_analysis
from src.text.model import TextModel,heuristic_text_risk
from src.url.model import URLModel
from src.url.features import extract_url_features,heuristic_url_risk,validate_url,url_scheme
from src.domain.rdap import lookup_domain,domain_age_risk
from src.correlation.brand import brand_domain_analysis,url_brand_hints
from src.correlation.cais import compute_cais
from src.correlation.graph import build_graph
from src.risk.fusion import fuse
from src.explainability.explain import explain
from src.explainability.shap_attribution import shap_explain_text,shap_explain_url
from src.logging_config import get_logger
from config.settings import classify_threat_level,MAX_URLS_ANALYZED
log=get_logger(__name__)
FALLBACK="deterministic fallback (train models to enable ML)"
CHANNELS_ALWAYS={SourceType.BROWSER,SourceType.SIMULATOR}      # declared channel is kept
CHANNELS_WITH_TEXT={SourceType.EMAIL,SourceType.SMS}            # kept when a message body exists
_URLISH=re.compile(r"(?i)^(?:(?:https?|ftp)://|www\.)\S+$")
def _is_url_payload(p):
    p=p.strip()
    return bool(_URLISH.match(p)) or (extract_urls(p)==[p] and " " not in p)
class CYGUARDEngine:
    def __init__(self):
        self.text_model=None; self.url_model=None
        # any failure (missing OR corrupt files) degrades to deterministic fallbacks; never prevents start-up
        try:self.text_model=TextModel()
        except Exception as e: log.warning("Text model unavailable, using fallback: %s",e)
        try:self.url_model=URLModel()
        except Exception as e: log.warning("URL model unavailable, using fallback: %s",e)
    # ---- helpers
    def infer_source(self,inp,qr=False,text=None,url=None):
        text=inp.text if text is None else text; url=inp.url if url is None else url
        if qr and text: base=SourceType.MESSAGE_QR
        elif qr: base=SourceType.QR
        elif text and url: base=SourceType.MESSAGE_URL
        elif url: base=SourceType.URL
        elif text: base=SourceType.TEXT
        else: raise InvalidInputError("Provide text, URL, or QR image.")
        d=inp.source_type
        if d in CHANNELS_ALWAYS: return d
        if d in CHANNELS_WITH_TEXT and text and not qr: return d
        return base
    def _predict_text(self,t,warnings):
        if self.text_model:
            try: return self.text_model.predict(t)
            except Exception as e: log.warning("Text model prediction failed: %s",type(e).__name__); warnings.append("Text model failed at prediction time; deterministic fallback used.")
        return {"risk":heuristic_text_risk(t),"label":None,"model":FALLBACK}
    def _predict_url(self,u):
        if self.url_model:
            try: return self.url_model.predict(u)
            except Exception as e: log.warning("URL model prediction failed: %s",type(e).__name__)
        f=extract_url_features(u); return {"risk":heuristic_url_risk(f),"label":None,"features":f,"model":FALLBACK}
    # ---- main
    def analyze(self,inp:AnalysisInput):
        warnings=[]; text=(inp.text or "").strip(); explicit_url=(inp.url or "").strip() or None; qr={}; candidates=[]; qr_urls=[]
        if inp.qr_image_base64:
            qr=decode_qr_base64(inp.qr_image_base64)
            for pl in qr.get("all_payloads",[qr["payload"]]):
                if _is_url_payload(pl): qr_urls.append(pl.strip())
                else:
                    text=(text+"\n"+pl).strip() if text else pl.strip()
                    if re.match(r"(?i)^[a-z][a-z0-9+.-]*:",pl.strip()) and not pl.strip().lower().startswith(("http","ftp")): warnings.append("QR payload uses a non-web scheme; treated as text and never opened.")
            if len(qr.get("all_payloads",[]))>1: warnings.append(f"{len(qr['all_payloads'])} QR codes found; all were analysed and the riskiest URL is reported.")
        if not text and not explicit_url and not qr_urls:
            log.info("Rejected input: no analyzable content (source=%s)",inp.source_type.value)
            raise InvalidInputError("No analyzable content supplied.")
        # ---- normalisation (text and URL are normalised separately, evidence merged)
        treport=normalize_text(text) if text else None
        ureport=normalize_text(explicit_url) if explicit_url else None
        normalized=treport.normalized if treport else ""
        if explicit_url:
            explicit_url=validate_url(ureport.normalized) if ureport.normalized.strip() else None   # InvalidURLError -> HTTP 400
        if explicit_url is None and ureport is not None and not text and not qr_urls: raise InvalidInputError("No analyzable content supplied.")
        # ---- URL candidates: explicit field first, then QR, then URLs embedded in the text
        if explicit_url: candidates.append(explicit_url)
        for u in qr_urls+extract_urls(normalized):
            try: v=validate_url(normalize_text(u).normalized)
            except InvalidURLError: continue
            if v not in candidates: candidates.append(v)
        candidates=candidates[:MAX_URLS_ANALYZED]
        if normalized.strip()=="" and text: text=""    # only zero-width chars etc.
        # ---- cognitive / text model
        cognitive=cognitive_analysis(normalized) if text else {"score":None,"signals":{},"matched_terms":{},"reasons":[]}
        if text: ta=self._predict_text(normalized,warnings)
        else: ta={"risk":None,"label":None,"model":"not applicable"}
        # ---- URL analysis: all candidates scored, riskiest becomes primary (explicit URL always primary)
        url=None; ua={"risk":None,"label":None,"features":{},"model":"not applicable"}
        if candidates:
            scored=[(u,self._predict_url(u)) for u in candidates]
            url,ua=scored[0] if explicit_url else max(scored,key=lambda s:s[1]["risk"])
            ua=dict(ua); ua["analyzed_url"]=url; ua["all_urls"]=candidates; ua["scheme"]=url_scheme(url)
            ua["per_url_risk"]={u:round(r["risk"],4) for u,r in scored}
            if len(candidates)>1: warnings.append(f"{len(candidates)} URLs found; the highest-risk one was analysed in depth (see url_analysis.per_url_risk).")
            if ua["scheme"]=="ftp": warnings.append("FTP is a non-web scheme; the URL was scored but is not a normal web destination.")
        # ---- domain intelligence
        domain={}; age=None
        if url:
            if inp.metadata.get("skip_domain_intelligence"): pass
            else:
                domain=lookup_domain(url); age=domain_age_risk(domain)
                if not domain.get("available"): warnings.append("Domain intelligence (RDAP) unavailable; domain age excluded from the score.")
        # ---- brand / CAIS / fusion
        brand=brand_domain_analysis(normalized,url)
        if url:
            hints=url_brand_hints(url)
            if hints and not brand["detected_brands"]: brand["url_brand_hints"]=hints; warnings.append("Brand name appears in the URL host but not in the message text (not scored): "+", ".join(hints))
        # combined obfuscation evidence (text + url)
        reps=[r for r in (treport,ureport) if r]
        orep=NormalizationReport("".join(r.original for r in reps),normalized or (ureport.normalized if ureport else ""),sum(r.zero_width_count for r in reps),sum(r.homoglyph_count for r in reps),any(r.mixed_script for r in reps),"")
        ob_score=deobfuscation_score(orep)
        cais=compute_cais(ta["risk"],ua["risk"],(brand.get("mismatch") if brand.get("detected_brands") and url else None),cognitive["score"])
        # absence of obfuscation is not evidence of safety: it contributes only when observed
        score,contrib=fuse(cais["score"],age,ob_score if ob_score>0 else None)
        pct=round(score*100,2)
        if ta["model"]==FALLBACK or ua["model"]==FALLBACK: warnings.append("Running with deterministic fallback for a missing/failed model component.")
        result={"risk_score":pct,"threat_level":classify_threat_level(pct),
                "text_analysis":ta,"url_analysis":ua,"cognitive_analysis":cognitive,"brand_analysis":brand,
                "domain_intelligence":domain,"qr_analysis":qr,"obfuscation_analysis":{"score":ob_score,"zero_width_count":orep.zero_width_count,"homoglyph_count":orep.homoglyph_count,"mixed_script":orep.mixed_script,"normalized":orep.normalized},
                "cais":cais,"risk_contributions":{k:round(v*100,2) for k,v in contrib.items()},
                "source_type":self.infer_source(inp,bool(qr),text or None,url),"warnings":warnings}
        result["explanations"]=explain(result)
        result["threat_graph"]=build_graph(text,url,brand,domain,result["obfuscation_analysis"],cognitive["score"])
        attrs={}
        if self.text_model and text: attrs["text"]=shap_explain_text(self.text_model.model,self.text_model.vec,normalized)
        if self.url_model and url: attrs["url"]=shap_explain_url(self.url_model.model,ua["features"],url,self.url_model.features)
        result["model_attribution"]=attrs
        log.info("analysis ok source=%s text_len=%d urls=%d risk=%.2f level=%s",result["source_type"].value,len(text),len(candidates),pct,result["threat_level"])
        return AnalysisResult(**result)
