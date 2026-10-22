import re
from email import policy
from email.parser import BytesParser
from email.utils import parseaddr
from html.parser import HTMLParser
class _Html(HTMLParser):
    BLOCK={"p","div","br","tr","li","h1","h2","h3","h4","h5","h6","table"}
    def __init__(s): super().__init__(convert_charrefs=True); s.out=[]; s.links=[]; s.skip=0
    def handle_starttag(s,tag,attrs):
        if tag in ("script","style"): s.skip+=1
        if tag in s.BLOCK: s.out.append("\n")
        if tag=="a":
            h=dict(attrs).get("href")
            if h and h.lower().startswith(("http://","https://","www.")): s.links.append(h)
    def handle_endtag(s,tag):
        if tag in ("script","style") and s.skip: s.skip-=1
        if tag in s.BLOCK: s.out.append("\n")
    def handle_data(s,d):
        if not s.skip: s.out.append(d)
def html_to_text(h):
    p=_Html()
    try: p.feed(h); p.close()
    except Exception: pass
    t=re.sub(r"[ \t\r\f\v]+"," ","".join(p.out)); t=re.sub(r"\n\s*\n+","\n",t).strip()
    extra=[l for l in dict.fromkeys(p.links) if l not in t]   # hidden href targets are the real destination
    return (t+("\n"+"\n".join(extra) if extra else "")).strip()
def _content(part):
    try: return part.get_content()
    except Exception:
        try: return (part.get_payload(decode=True) or b"").decode(part.get_content_charset() or "utf-8","replace")
        except Exception: return ""
def parse_email(raw):
    empty={"from":"","to":"","subject":"","body":""}
    try:
        msg=BytesParser(policy=policy.default).parsebytes(raw if isinstance(raw,(bytes,bytearray)) else str(raw).encode("utf-8","replace"))
        plain=[];html=[]
        for p in (msg.walk() if msg.is_multipart() else [msg]):
            if p.is_multipart() or p.get_content_disposition()=="attachment": continue
            ct=p.get_content_type()
            if ct=="text/plain": plain.append(_content(p))
            elif ct=="text/html": html.append(html_to_text(_content(p)))
        body="\n".join(x for x in (plain or html) if x)
        if plain and html:   # also surface link targets that only exist in the HTML alternative
            body+="".join("\n"+l for l in re.findall(r"https?://[^\s<>\"']+"," ".join(html)) if l not in body)
        return {"from":parseaddr(str(msg.get("From","") or ""))[1],"to":parseaddr(str(msg.get("To","") or ""))[1],"subject":str(msg.get("Subject","") or ""),"body":body}
    except Exception:
        return empty
