import re, unicodedata, urllib.parse
from dataclasses import dataclass,asdict
from src.logging_config import get_logger
log=get_logger(__name__)
ZERO_WIDTH=set("\u200b\u200c\u200d\u2060\ufeff\u00ad")
# common Cyrillic/Greek confusables mapped to Latin
CONFUSABLES={"а":"a","А":"A","е":"e","Е":"E","о":"o","О":"O","р":"p","Р":"P","с":"c","С":"C","х":"x","Х":"X","у":"y","У":"Y","і":"i","І":"I","ј":"j","Ј":"J","ӏ":"l","Ь":"b","ν":"v","ο":"o","ρ":"p","χ":"x","Α":"A","Β":"B","Ε":"E","Ζ":"Z","Η":"H","Ι":"I","Κ":"K","Μ":"M","Ν":"N","Ο":"O","Ρ":"P","Τ":"T","Υ":"Y","Χ":"X"}
@dataclass
class NormalizationReport:
    original:str; normalized:str; zero_width_count:int; homoglyph_count:int; mixed_script:bool; url_decoded:str
def normalize_text(text):
    original=text
    zw=sum(c in ZERO_WIDTH for c in text); text="".join(c for c in text if c not in ZERO_WIDTH)
    text=unicodedata.normalize("NFKC",text)
    scripts=set()
    for c in text:
        if c.isalpha():
            nm=unicodedata.name(c,"")
            scripts.add(nm.split(" ")[0] if nm else "UNKNOWN")   # LATIN / CYRILLIC / GREEK / DEVANAGARI ...
    mixed=len(scripts)>1   # computed BEFORE confusables are folded, otherwise the evidence is destroyed
    hg=sum(c in CONFUSABLES for c in text); text="".join(CONFUSABLES.get(c,c) for c in text)
    return NormalizationReport(original,text,zw,hg,mixed,urllib.parse.unquote(text))
_FILE_EXT={"txt","pdf","doc","docx","xls","xlsx","ppt","pptx","png","jpg","jpeg","gif","zip","py","js","json","csv","md","log","exe","html","htm"}
_TRAIL=".,;:!?)]}'\""
def extract_urls(text):
    """Return URLs (explicit scheme, www., or bare domain) found in text, in order, de-duplicated.
    Email addresses (incl. their domains) and file names such as report.pdf are not URLs."""
    pat=r'(?:(?:https?|ftp)://|www\.)[^\s<>"\']+|(?<![@\w.\-])(?:[a-z0-9-]+\.)+[a-z]{2,}(?:/[^\s<>"\']*)?'
    out=[]
    for m in re.finditer(pat,text or "",flags=re.I):
        u=m.group(0).rstrip(_TRAIL)
        if not u: continue
        if not re.match(r"(?i)(https?|ftp)://|www\.",u):
            tld=u.split("/")[0].rsplit(".",1)[-1].lower()
            if tld in _FILE_EXT: continue
        if u not in out: out.append(u)
    return out
def deobfuscation_score(report):
    raw=min(1.0,(report.zero_width_count*0.12)+(report.homoglyph_count*0.15)+(0.35 if report.mixed_script else 0))
    return min(1.0,raw)
