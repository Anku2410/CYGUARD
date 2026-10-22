import json,re
from urllib.parse import urlparse
from config.settings import BRANDS_CONFIG_PATH,load_json
def _cfg(): return load_json(BRANDS_CONFIG_PATH)
def load_brands():
    b=_cfg().get("brands")
    if not isinstance(b,list): from src.exceptions import ConfigurationError; raise ConfigurationError("brands.json: 'brands' list missing")
    return b
def _has(alias,t): return re.search(r"(?<![a-z0-9])"+re.escape(alias)+r"(?![a-z0-9])",t) is not None
def detect_brands(text):
    """Word-boundary alias match (so 'amazonian', 'pineapple', 'asbi' do not match). Aliases that are also
    common English words (apple, windows, outlook, chase) additionally need account/security context."""
    t=(text or "").lower(); cfg=_cfg(); amb={a.lower() for a in cfg.get("ambiguous_aliases",[])}
    ctx=[c.lower() for c in cfg.get("context_words",[])]; has_ctx=any(_has(c,t) for c in ctx); found=[]
    for b in load_brands():
        for a in (x.lower() for x in b["aliases"]):
            if _has(a,t) and (a not in amb or has_ctx): found.append(b); break
    return found
def _host(url):
    try: return (urlparse(url if "://" in url else "http://"+url).hostname or "").lower()
    except ValueError: return ""
def url_brand_hints(url):
    """Brands whose name appears in the URL host (informational only; does not change the scored mismatch)."""
    h=_host(url or ""); hits=[]
    for b in load_brands():
        if any(re.sub(r"[^a-z0-9]","",a.lower()) in re.sub(r"[^a-z0-9]","",h) for a in b["aliases"] if len(a)>=4 or a.lower()==b["name"].lower()): hits.append(b["name"])
    return hits
def brand_domain_analysis(text,url):
    brands=detect_brands(text)
    if not brands: return {"detected_brands":[],"mismatch":0.0,"details":[]}
    names=[b["name"] for b in brands]
    if not url: return {"detected_brands":names,"mismatch":0.0,"details":[],"note":"Brand mentioned but no URL to compare."}
    host=_host(url); details=[]; mismatches=0
    for b in brands:
        ok=any(host==d or host.endswith("."+d) for d in b["legitimate_domains"])
        details.append({"brand":b["name"],"domain":host,"legitimate":ok}); mismatches+=int(not ok)
    return {"detected_brands":names,"mismatch":mismatches/max(1,len(brands)),"details":details}
