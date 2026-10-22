import ipaddress,time,requests
from datetime import datetime,timezone
from urllib.parse import urlparse
from config.settings import RDAP_TIMEOUT_SECONDS,RDAP_CACHE_TTL_SECONDS
from src.exceptions import DomainLookupError
from src.logging_config import get_logger
log=get_logger(__name__)
_cache={}; _FAIL_TTL=300; _MAX_CACHE=2048
def domain_from_url(url):
    try: host=(urlparse(url if "://" in url else "http://"+url).hostname or "").lower()
    except ValueError: return ""
    return host[4:] if host.startswith("www.") else host
def _store(d,out,ttl):
    if len(_cache)>=_MAX_CACHE: _cache.pop(next(iter(_cache)))
    _cache[d]={"time":time.time(),"ttl":ttl,"data":out}; return out
def lookup_domain(url):
    d=domain_from_url(url)
    if not d:return {"available":False,"reason":"No domain"}
    try: ipaddress.ip_address(d); return {"available":False,"domain":d,"reason":"IP address host has no RDAP domain record"}
    except ValueError: pass
    if "." not in d: return {"available":False,"domain":d,"reason":"Single-label host has no RDAP domain record"}
    now=time.time(); c=_cache.get(d)
    if c and now-c["time"]<c["ttl"]:return c["data"]
    try:
        r=requests.get("https://rdap.org/domain/"+d,timeout=RDAP_TIMEOUT_SECONDS,headers={"Accept":"application/rdap+json"})
        if r.status_code>=400: raise DomainLookupError(f"RDAP status {r.status_code}")
        data=r.json()
        if not isinstance(data,dict): raise DomainLookupError("Malformed RDAP response")
        created=None
        for e in data.get("events") or []:
            if isinstance(e,dict) and e.get("eventAction") in ("registration","registered"): created=e.get("eventDate"); break
        age_days=None
        if created:
            try:
                dt=datetime.fromisoformat(str(created).replace("Z","+00:00"))
                if dt.tzinfo is None: dt=dt.replace(tzinfo=timezone.utc)
                age=(datetime.now(timezone.utc)-dt).days
                age_days=age if age>=0 else None   # a registration date in the future is invalid data, not "brand new"
            except ValueError: log.info("RDAP: unparseable registration date for %s",d)
        ents=data.get("entities"); registrar=ents[0].get("handle") if isinstance(ents,list) and ents and isinstance(ents[0],dict) else None
        return _store(d,{"available":True,"domain":d,"registered_at":created,"age_days":age_days,"registrar":registrar},RDAP_CACHE_TTL_SECONDS)
    except Exception as e:
        log.info("RDAP lookup failed for %s: %s",d,type(e).__name__)
        return _store(d,{"available":False,"domain":d,"reason":str(e) or type(e).__name__},_FAIL_TTL)   # failures cached briefly only
def domain_age_risk(info):
    if not info.get("available") or info.get("age_days") is None:return None
    a=info["age_days"]
    if a<0:return None
    if a<=7:return 1.0
    if a<=30:return .8
    if a<=90:return .6
    if a<=365:return .35
    return .1
