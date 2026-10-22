import math,re,ipaddress
from urllib.parse import urlparse,unquote
from collections import Counter
from src.exceptions import InvalidURLError
SUSPICIOUS_TOKENS={"login","verify","secure","account","update","confirm","bank","wallet","password","signin","support","invoice","suspended","unlock","auth","payment"}
WEB_SCHEMES={"http","https"}; ALLOWED_SCHEMES={"http","https","ftp"}
def shannon_entropy(s):
    if not s:return 0.0
    c=Counter(s); n=len(s)
    return -sum((v/n)*math.log2(v/n) for v in c.values())
def normalize_url(url):
    url=(url or "").strip()
    if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://",url): return "http://"+url
    return url
def validate_url(url):
    """Return a normalised, parsed-safe URL or raise InvalidURLError. Only http/https/ftp are accepted;
    javascript:, data:, file:, mailto:, chrome: etc. are rejected and never fetched or executed."""
    u=(url or "").strip()
    if not u: raise InvalidURLError("Empty URL.")
    if re.search(r"\s",u): raise InvalidURLError("URL must not contain whitespace.")
    m=re.match(r"^([a-zA-Z][a-zA-Z0-9+.-]*):",u)
    if m:
        rest=u[m.end():]
        if rest.startswith("//"):
            if m.group(1).lower() not in ALLOWED_SCHEMES: raise InvalidURLError(f"Unsupported URL scheme '{m.group(1).lower()}'. Only http/https/ftp are analysed.")
        elif not re.match(r"^\d+([/?#]|$)",rest):   # not host:port -> a non-web scheme like javascript: / mailto:
            raise InvalidURLError(f"Unsupported URL scheme '{m.group(1).lower()}'. Only http/https/ftp are analysed.")
    elif u.startswith(("/","?","#","://")) or u.startswith("//"): raise InvalidURLError("Relative or incomplete URL.")
    full=normalize_url(u)
    try:
        p=urlparse(full); host=p.hostname; _=p.port
    except ValueError as e: raise InvalidURLError(f"Malformed URL: {e}") from e
    if not host: raise InvalidURLError("URL has no host.")
    if host.startswith("[") or ":" in host: pass
    else:
        try: ipaddress.ip_address(host)
        except ValueError:
            labels=host.rstrip(".").split(".")
            if any(l=="" for l in labels): raise InvalidURLError("Hostname contains an empty label.")
            if any(l.startswith("-") or l.endswith("-") for l in labels): raise InvalidURLError("Hostname label may not start or end with '-'.")
            if len(host)>253: raise InvalidURLError("Hostname too long.")
    return full
def url_scheme(url):
    return urlparse(normalize_url(url)).scheme.lower()
def extract_url_features(url):
    u=normalize_url(url)
    try:
        p=urlparse(u); host=(p.hostname or "").lower(); scheme=p.scheme.lower(); path=p.path or ""; query=p.query; fragment=p.fragment
    except ValueError:   # never crash on exotic input (invalid IPv6 etc.)
        host,scheme,path,query,fragment="","http","","",""
    try: ipaddress.ip_address(host); is_ip=1
    except ValueError: is_ip=0
    labels=host.split(".") if host else []
    digit=sum(c.isdigit() for c in host)/max(1,len(host)); special=sum(not c.isalnum() for c in host)/max(1,len(host))
    decoded=unquote(unquote(u))   # percent-encoding must not hide suspicious tokens
    tokens=[t for t in re.split(r"[^a-z0-9]+",decoded.lower()) if t]
    return {
      "url_length":len(u),"host_length":len(host),"path_length":len(path),"subdomain_count":max(0,len(labels)-2),
      "dot_count":host.count("."),"hyphen_count":host.count("-"),"digit_ratio":digit,"special_ratio":special,
      "entropy":shannon_entropy(host),"is_https":int(scheme=="https"),"is_ip":is_ip,
      "suspicious_token_count":sum(t in SUSPICIOUS_TOKENS for t in tokens),"query_count":len(query),
      "fragment_present":int(bool(fragment)),"punycode":int("xn--" in host),"tld_length":len(labels[-1]) if labels else 0,
      "has_at":int("@" in u),"double_slash_path":int("//" in path)
    }
def heuristic_url_risk(f):
    score=0
    score += min(f["url_length"]/150,1)*.08 + min(f["entropy"]/5.5,1)*.18
    score += min(f["subdomain_count"]/4,1)*.12 + min(f["suspicious_token_count"]/4,1)*.20
    score += f["is_ip"]*.15 + f["punycode"]*.10 + f["has_at"]*.10 + f["double_slash_path"]*.05
    score += min(f["digit_ratio"]*2,1)*.04
    score += (0 if f["is_https"] else .04)
    return min(1,score)
