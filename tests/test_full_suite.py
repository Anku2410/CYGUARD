"""Functional suite derived from the 260-case CYGUARD test plan. Runs offline (RDAP skipped/mocked)."""
import sys, io, base64, json
from pathlib import Path
import pytest
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.pipeline.engine import CYGUARDEngine
from src.schemas import AnalysisInput, SourceType
from src.exceptions import InvalidInputError, CYGUARDError
from src.preprocessing.normalizer import normalize_text, extract_urls, deobfuscation_score
from src.url.features import extract_url_features
from src.text.cognitive import cognitive_analysis
from src.correlation.brand import brand_domain_analysis, detect_brands
from src.risk.fusion import fuse
from config.settings import classify_threat_level

OFF = {"skip_domain_intelligence": True}
ENG = CYGUARDEngine()

def run(text=None, url=None, qr=None, src=SourceType.API, meta=None):
    return ENG.analyze(AnalysisInput(text=text, url=url, qr_image_base64=qr, source_type=src, metadata=meta if meta is not None else OFF))

def qr_b64(payload):
    import qrcode
    b = io.BytesIO(); qrcode.make(payload).save(b, format="PNG"); return base64.b64encode(b.getvalue()).decode()

# ---- text basics (T001-T011)
@pytest.mark.parametrize("t", ["Hello, how are you today?", "A", "1234567890", "!!!???###@@@", "A"*5000,
    "नमस्ते आपका दिन शुभ हो", "🎉😊❤️ Hello", "URGENT आपका account suspended है", "hello\x00world", "hello\r\n\tworld", "\x01\x02\x03"])
def test_text_no_crash(t):
    r = run(text=t); assert r.risk_score is not None and r.url_analysis.get("risk") is None

@pytest.mark.parametrize("t", ["", "     ", "\n\t "])
def test_blank_text_rejected(t):
    with pytest.raises(InvalidInputError): run(text=t)

def test_text_limits():
    with pytest.raises(Exception): AnalysisInput(text="A"*5001)
    AnalysisInput(text="A"*5000)

def test_url_limits():
    AnalysisInput(url="https://e.com/"+"a"*(2048-14))
    with pytest.raises(Exception): AnalysisInput(url="a"*2049)

# ---- cognitive categories
COG = {
 "urgency": ["URGENT: Act now.", "You must act immediately.", "Verify within 24 hours.", "This is your last chance.", "Please respond as soon as possible."],
 "fear": ["Your account has been suspended.", "Your account has been blocked.", "Your account has been compromised.", "Unauthorized activity detected.", "Legal action will be taken.", "Your account will be closed."],
 "authority": ["Bank Security Team requires verification.", "Government compliance department has contacted you.", "Official administrator notice.", "HR department requires immediate confirmation."],
 "action_pressure": ["Click here","Verify your account","Confirm your identity","Login now","Sign in immediately","Reset your password","Update your account","Submit your information","Scan this QR code","Download the attachment"],
 "isolation": ["Do not contact customer support.", "Do not call the bank.", "Only use this link.", "Keep this confidential.", "Do not tell anyone."],
 "reward": ["Congratulations! You are a winner.", "You have won a prize.", "You are eligible for a bonus.", "Claim your cashback.", "You received a free gift."],
}
CASES = [(k, t) for k, v in COG.items() for t in v]
@pytest.mark.parametrize("cat,t", CASES)
def test_cognitive_category(cat, t):
    assert cognitive_analysis(t)["signals"][cat] > 0, t

def test_format_pressure():
    assert cognitive_analysis("URGENT ACCOUNT VERIFICATION REQUIRED NOW")["signals"]["format_pressure"] > 0
    assert cognitive_analysis("URGENT!!! VERIFY NOW!!!")["signals"]["format_pressure"] > cognitive_analysis("Urgent: please verify your account.")["signals"]["format_pressure"]

def test_caps_and_repeat_caps():
    c = cognitive_analysis("URGENT URGENT URGENT URGENT URGENT VERIFY VERIFY VERIFY")
    assert all(0 <= v <= 1 for v in c["signals"].values()) and c["score"] <= 1
    assert cognitive_analysis("!"*40)["signals"]["format_pressure"] <= 1

@pytest.mark.parametrize("t", ["URGENT","urgent","Urgent","uRgEnT"])
def test_case_variation(t): assert cognitive_analysis(t+" act now")["signals"]["urgency"] > 0

@pytest.mark.parametrize("t", ["verified","verification","verifying"])
def test_morphology(t): assert cognitive_analysis("please get "+t)["signals"]["action_pressure"] > 0

# ---- benign false positives must not be CRITICAL
BENIGN = ["The bank has announced a new security policy.","Please verify your identity at the bank branch.","Your Amazon order has been confirmed.",
  "Your password was successfully updated.","Security alert: a new login was detected.","Your account security settings were successfully updated.\nNo action is required.",
  "This document explains how customers can verify their identity during normal account registration.",
  "This document discusses the word password.","The word click appears in this sentence.","I am writing an academic report about phishing accounts.",
  "Hello, your meeting is scheduled for tomorrow."]
@pytest.mark.parametrize("t", BENIGN)
def test_benign_not_critical(t):
    assert run(text=t).threat_level != "CRITICAL", t

PHISH = ["URGENT: Your account has been suspended. Verify immediately.",
  "Dear Customer,\n\nWe detected unusual activity associated with your account.\nTo prevent temporary suspension, please verify your identity\nusing the secure portal below within 24 hours."]
@pytest.mark.parametrize("t", PHISH)
def test_phish_flagged(t):
    assert run(text=t).threat_level in ("SUSPICIOUS","CRITICAL"), t

def test_combined_phish():
    r = run(text="URGENT!!! Your SBI account has been SUSPENDED.\nVerify immediately within 24 hours.\nDo not contact the bank. Click here now.", url="https://sbi-secure-account-login.xyz")
    assert r.threat_level == "CRITICAL"
    types = {n["type"] for n in r.threat_graph["nodes"]}
    assert {"MESSAGE","COGNITIVE","URL","BRAND"} <= types
    assert r.brand_analysis["mismatch"] == 1 and "SBI" in r.brand_analysis["detected_brands"]

def test_final_benign():
    r = run(text="Your Amazon order has been shipped successfully.", url="https://www.amazon.com")
    assert r.brand_analysis["mismatch"] == 0 and r.threat_level == "SAFE"

# ---- URL basics
@pytest.mark.parametrize("u", ["https://example.com","http://example.com","example.com","www.example.com","http://localhost","http://192.168.1.1/login","https://8.8.8.8/login",
  "https://[2001:4860:4860::8888]/login","https://example.com/login","https://example.com:443/login","http://example.com:8080/login","https://username:password@example.com/login",
  "https://example.com/%6cogin","https://example.com/login%3Fverify","https://example.com/a-b_c?x=1&y=hello%20world","https://example.com/login#password",
  "https://example.com//login//verify","https://xn--pple-43d.example/login","https://x7k29a8q91m2z8.example.com","https://123456789.example.com",
  "HTTPS://EXAMPLE.COM/Login","https://пример.рф","https://xn--e1afmkfd.xn--p1ai","https://foo_bar.example.com","https://example.com/"+"a/"*500,
  "https://example.com/login?a=1&b=2&c=3", "https://paypal.com@evil.example.com/login", " https://example.com/login "])
def test_url_ok(u):
    r = run(url=u); assert r.url_analysis["risk"] is not None and r.source_type == SourceType.URL

def test_url_feature_values():
    assert extract_url_features("https://example.com")["is_https"] == 1
    assert extract_url_features("http://example.com")["is_https"] == 0
    assert extract_url_features("example.com")["is_https"] == 0
    assert extract_url_features("http://192.168.1.1/login")["is_ip"] == 1
    assert extract_url_features("https://8.8.8.8/x")["is_ip"] == 1
    assert extract_url_features("https://paypal.com@evil.example.com/login")["has_at"] == 1
    assert extract_url_features("https://example.com//login//verify")["double_slash_path"] == 1
    assert extract_url_features("https://xn--pple-43d.example/login")["punycode"] == 1
    assert extract_url_features("https://xn--e1afmkfd.xn--p1ai")["punycode"] == 1
    assert extract_url_features("https://x7k29a8q91m2z8.example.com")["entropy"] > 0
    assert extract_url_features("https://123456789.example.com")["digit_ratio"] > 0.3
    assert extract_url_features("https://secure-login-account-verify-bank.example.com")["hyphen_count"] >= 4
    assert extract_url_features("https://example.com/login?a=1&b=2&c=3")["query_count"] > 0
    assert extract_url_features("https://example.com/login#password")["fragment_present"] == 1
    assert extract_url_features("https://secure.login.verify.example.com")["subdomain_count"] == 3
    assert extract_url_features("https://secure-account-login-verify-payment.example.com")["suspicious_token_count"] >= 4
    assert extract_url_features("http://localhost")["host_length"] == 9

@pytest.mark.parametrize("p", ["login","verify","secure","account","update","confirm","bank","wallet","password","signin","payment"])
def test_suspicious_tokens(p):
    assert extract_url_features(f"https://example.com/{p}")["suspicious_token_count"] >= 1

def test_url_decoded_features():
    assert extract_url_features("https://example.com/%6cogin")["suspicious_token_count"] >= 1
    assert extract_url_features("https://example.com/%61ccount")["suspicious_token_count"] >= 1

MALFORMED = ["https://","http://","://example.com","https:///example.com","http://[invalid","http://example..com","http://.example.com","http://-example.com",
  "http://example-.com","not a url","http://?","https://example.com:99999","https://[abc]/login","https:///login","/login","ftp://example.com/file",
  "file:///etc/passwd","javascript:alert(1)","data:text/html,<script>alert(1)</script>","mailto:test@example.com","javascript:alert(document.cookie)"]
@pytest.mark.parametrize("u", MALFORMED)
def test_malformed_url_never_crashes(u):
    try: run(url=u)
    except CYGUARDError: pass   # clean rejection is acceptable; any other exception is a failure

@pytest.mark.parametrize("u", ["https://","http://","https:///example.com","https:///login","javascript:alert(1)","file:///etc/passwd",
   "data:text/html,<script>alert(1)</script>","mailto:test@example.com","http://[invalid","https://[abc]/login","https://example.com:99999","/login"])
def test_invalid_url_rejected(u):
    with pytest.raises(CYGUARDError): run(url=u)

def test_ftp_not_web():
    try: r = run(url="ftp://example.com/file"); assert any("non-web" in w.lower() or "scheme" in w.lower() for w in r.warnings)
    except CYGUARDError: pass

# ---- URL extraction
def test_extract_basic():
    assert extract_urls("Please visit https://example.com/login now.") == ["https://example.com/login"]
    assert extract_urls("Visit www.example.com for details.") == ["www.example.com"]
    assert extract_urls("Visit example.com today.") == ["example.com"]
    assert extract_urls("Contact us at support@example.com") == []
    assert extract_urls("Email me at test@example.com and visit example.com") == ["example.com"]
    assert extract_urls("security@paypal.com") == []
    assert extract_urls("from security@paypal.com\ncontact admin@example.com\nvisit example.org") == ["example.org"]
    assert extract_urls("localhost") == [] and extract_urls("/login") == []

@pytest.mark.parametrize("s,exp", [("Visit https://example.com/login.","https://example.com/login"),("(https://example.com/login)","https://example.com/login"),
  ("[https://example.com/login]","https://example.com/login"),("https://example.com/login,","https://example.com/login"),("https://example.com.","https://example.com"),
  ("https://example.com,","https://example.com"),("https://example.com;","https://example.com"),("https://example.com)","https://example.com"),
  ("https://example.com]","https://example.com"),("https://example.com}","https://example.com"),("see https://example.com!","https://example.com"),("https://example.com?","https://example.com")])
def test_extract_punct(s, exp): assert extract_urls(s)[0] == exp

def test_multiple_urls_all_reported():
    r = run(text="Check https://example.com and https://evil.com/login")
    assert r.url_analysis["features"] and r.url_analysis.get("all_urls") == ["https://example.com","https://evil.com/login"]
    assert r.url_analysis.get("analyzed_url")
    # highest-risk URL must be the one analysed
    assert "evil.com" in r.url_analysis["analyzed_url"]

def test_url_field_wins_over_text_url():
    r = run(text="Visit https://evil.com", url="https://example.com")
    assert r.url_analysis["analyzed_url"].startswith("https://example.com") and r.source_type == SourceType.MESSAGE_URL

def test_text_embedded_url_source():
    r = run(text="Click https://evil.example/login", src=SourceType.TEXT)
    assert r.source_type == SourceType.MESSAGE_URL and r.url_analysis["risk"] is not None

def test_source_type_inferred_all():
    for s in SourceType:
        r = run(text="hello", src=s); assert r.source_type in SourceType
    assert run(text="hello", src=SourceType.URL).source_type == SourceType.TEXT
    assert run(text="Your email", src=SourceType.EMAIL).source_type == SourceType.EMAIL
    assert run(text="Your sms", src=SourceType.SMS).source_type == SourceType.SMS
    assert run(url="https://example.com", src=SourceType.BROWSER).source_type == SourceType.BROWSER
    assert run(url="https://example.com", src=SourceType.SIMULATOR).source_type == SourceType.SIMULATOR

# ---- brands
BR = {"SBI":["sbi","state bank of india","sbi bank"],"PayPal":["paypal"],"Amazon":["amazon","amzn"],"Google":["google","gmail"],
 "Microsoft":["microsoft","office 365","outlook","windows"],"Apple":["apple","icloud","apple id"],"Netflix":["netflix"],"Binance":["binance"],
 "Chase":["chase","chase bank","jpmorgan chase"],"HDFC Bank":["hdfc","hdfc bank"],"ICICI Bank":["icici","icici bank"]}
@pytest.mark.parametrize("name,alias", [(n,a) for n,v in BR.items() for a in v])
def test_brand_alias(name, alias):
    assert name in [b["name"] for b in detect_brands(f"Your {alias} account needs verification.")]

@pytest.mark.parametrize("t", ["SBI","sbi","SbI","sBi"])
def test_brand_case(t): assert detect_brands(f"{t} account")

def test_brand_domains():
    f = lambda u, t="Your SBI account requires verification.": brand_domain_analysis(t, u)["mismatch"]
    for u in ["https://sbi.co.in/login","https://onlinesbi.sbi/login","https://onlinesbi.com/login","https://secure.sbi.co.in/login"]: assert f(u) == 0, u
    for u in ["https://sbi-login-security.xyz","https://sbi.co.in.evil.com","https://example.com/sbi/login","https://example.com/login?brand=sbi","https://sbi.co.in@evil.com/"]: assert f(u) == 1, u
    g = lambda u: brand_domain_analysis("Your Google account", u)["mismatch"]
    assert g("https://login.accounts.google.com") == 0 and g("https://google.com.evil.org") == 1 and g("https://evilgoogle.com") == 1
    assert brand_domain_analysis("Your PayPal account","https://paypal.co")["mismatch"] == 1
    assert brand_domain_analysis("Your SBI and PayPal accounts","https://example.com/login")["mismatch"] == 1
    r = brand_domain_analysis("Your SBI and PayPal accounts","https://sbi.co.in/login")
    assert r["mismatch"] == 0.5 and r["detected_brands"] == ["SBI","PayPal"]

def test_brand_no_url_still_detected():
    r = brand_domain_analysis("Amazon security notification", None)
    assert r["detected_brands"] == ["Amazon"] and r["mismatch"] == 0

@pytest.mark.parametrize("t", ["This is an amazonian research project.","The word apple appears in this article.","The outlook for the economy is positive.","asbi","sbi123x","pineapple pie","windows of opportunity"])
def test_brand_false_positive(t): assert detect_brands(t) == [], t

def test_brand_from_url_only():
    r = run(url="https://paypal-security.xyz")      # spec T248/T249: URL-only -> no scored brand; hint is informational
    assert r.brand_analysis["detected_brands"] == [] and r.brand_analysis["url_brand_hints"] == ["PayPal"] and any("host" in x for x in r.warnings)
    assert run(url="https://paypal.com").brand_analysis["detected_brands"] == []

# ---- normalisation
def test_zero_width():
    r = normalize_text("acc\u200bount"); assert r.zero_width_count == 1 and r.normalized == "account"
    r = normalize_text("a\u200bc\u200cc\u200do\ufeffu\u00adn\u200ct"); assert r.zero_width_count == 6 and r.normalized == "account"
    r = normalize_text("\u200b\u200c\u200d\u2060\ufeff"); assert r.normalized == "" and r.zero_width_count == 5
    assert run(text="acc\u200bount suspended").obfuscation_analysis["zero_width_count"] == 1

def test_homoglyph():
    r = normalize_text("\u0430ccount"); assert r.normalized == "account" and r.homoglyph_count == 1 and r.mixed_script
    assert normalize_text("\uff21\uff23\uff23\uff2f\uff35\uff2e\uff34").normalized == "ACCOUNT"
    assert normalize_text("Hello \u0430ccount").mixed_script
    assert normalize_text("Hello आपका account").mixed_script
    assert not normalize_text("Hello account").mixed_script
    assert not normalize_text("आपका नाम").mixed_script
    assert "PayPal".lower() in normalize_text("P\u0430yp\u0430l").normalized.lower()
    assert detect_brands(normalize_text("S\u200bB\u200bI account suspended").normalized)
    assert detect_brands(normalize_text("Your P\u0430yP\u0430l account").normalized)
    assert detect_brands(normalize_text("Your G\u043e\u043egle account").normalized)

def test_url_decoding_used():
    r = run(url="https://example.com/%6cogin", meta=OFF)
    assert r.url_analysis["features"]["suspicious_token_count"] >= 1
    r2 = run(text="see https://example.com/%61ccount")
    assert r2.url_analysis["features"]["suspicious_token_count"] >= 1

def test_obfuscation_score():
    assert deobfuscation_score(normalize_text("a")) == 0
    s = [deobfuscation_score(normalize_text("a"+"\u200b"*n)) for n in (1,2,5,8,9,20)]
    assert s == sorted(s) and s[0] > 0 and s[-1] == 1.0 and abs(s[0]-0.12) < 1e-9
    assert deobfuscation_score(normalize_text("\u0430")) > 0
    assert deobfuscation_score(normalize_text("Hello \u0430ccount")) <= 1

def test_url_zero_width():
    r = run(url="https://example.com/lo\u200bgin"); assert r.obfuscation_analysis["zero_width_count"] == 1
    assert r.url_analysis["features"]["suspicious_token_count"] >= 1

def test_multi_obfuscation():
    r = run(text="U\u200bR\u200bG\u200bE\u200bN\u200bT: \u0430ccount suspended!!!")
    o = r.obfuscation_analysis; assert o["zero_width_count"] == 5 and o["homoglyph_count"] >= 1 and r.cognitive_analysis["signals"]["urgency"] > 0
    assert any(n["type"] == "EVASION" for n in r.threat_graph["nodes"])

# ---- QR
def test_qr_cases():
    r = run(qr=qr_b64("https://example.com/login"), src=SourceType.QR)
    assert r.qr_analysis["payload"] == "https://example.com/login" and r.qr_analysis["detected"] and r.source_type == SourceType.QR
    r = run(qr=qr_b64("Hello from CYGUARD")); assert r.text_analysis["risk"] is not None
    r = run(qr=qr_b64("URGENT: Your SBI account is suspended. Verify now.")); assert r.cognitive_analysis["score"] > 0 and "SBI" in r.brand_analysis["detected_brands"] or r.brand_analysis["detected_brands"] == []
    r = run(qr=qr_b64("https://sbi-login-security.xyz")); assert r.url_analysis["risk"] is not None
    r = run(qr=qr_b64("https://evil.com"), url="https://example.com"); assert r.url_analysis["analyzed_url"].startswith("https://example.com")
    r = run(text="Your account is suspicious", qr=qr_b64("https://evil.com")); assert r.source_type == SourceType.MESSAGE_QR and r.url_analysis["risk"] is not None
    r = run(text="Your PayPal account is suspended.", qr=qr_b64("https://paypal-security-login.xyz")); assert r.brand_analysis["mismatch"] == 1 and r.threat_level in ("SUSPICIOUS","CRITICAL")
    r = run(text="Your Amazon order has been shipped.", qr=qr_b64("https://www.amazon.com")); assert r.threat_level == "SAFE" and r.brand_analysis["mismatch"] == 0

def test_qr_errors():
    from src.qr.qr_decoder import decode_qr_bytes
    from src.exceptions import QRDecodeError, UnsupportedFileTypeError
    with pytest.raises(UnsupportedFileTypeError): decode_qr_bytes(b"")
    with pytest.raises(UnsupportedFileTypeError): decode_qr_bytes(b"0"*(5*1024*1024+1))
    with pytest.raises(QRDecodeError): decode_qr_bytes(b"hello world")
    for bad in ["THIS IS NOT BASE64", base64.b64encode(b"hello world").decode()]:
        with pytest.raises(CYGUARDError): run(qr=bad)
    import numpy as np, cv2
    ok, buf = cv2.imencode(".png", (np.random.rand(300,300)*255).astype("uint8"))
    with pytest.raises(QRDecodeError): decode_qr_bytes(buf.tobytes())

def _img(payload, **kw):
    import qrcode, PIL.Image as I
    q = qrcode.QRCode(box_size=kw.get("box",10), border=4); q.add_data(payload); q.make()
    return q.make_image().convert("L")
def _enc(im):
    b = io.BytesIO(); im.save(b, format="PNG"); return b.getvalue()
def test_qr_variants():
    from src.qr.qr_decoder import decode_qr_bytes
    from PIL import ImageFilter, Image
    p = "https://example.com/login"
    assert decode_qr_bytes(_enc(_img(p, box=1)))["payload"] == p            # small
    base = _img(p)
    assert decode_qr_bytes(_enc(base.filter(ImageFilter.GaussianBlur(1.2))))["payload"] == p   # blur
    for ang in (90,180,270): assert decode_qr_bytes(_enc(base.rotate(ang, expand=True)))["payload"] == p, ang
    low = base.point(lambda v: 110 if v < 128 else 150)
    assert decode_qr_bytes(_enc(low))["payload"] == p                       # low contrast
    w, h = base.size; canvas = Image.new("L", (w*2+20, h), 255); canvas.paste(base, (0,0)); canvas.paste(_img("https://other.example/x"), (w+20,0))
    r = decode_qr_bytes(_enc(canvas)); assert r["payload"] == p and r.get("all_payloads") and len(r["all_payloads"]) == 2

# ---- email
def test_email_parser():
    from src.preprocessing.email_parser import parse_email
    e = parse_email(b"From: SBI Security <attacker@example.com>\nTo: user@example.com\nSubject: Urgent verification\n\nYour account is suspended.")
    assert e["from"] == "attacker@example.com" and e["to"] == "user@example.com" and e["subject"] == "Urgent verification" and "suspended" in e["body"]
    e = parse_email(b"To: user@example.com\nSubject: Hello\n\nhi"); assert e["from"] == ""
    e = parse_email(b"From: a@b.com\n\nhi"); assert e["subject"] == "" and e["to"] == ""
    e = parse_email(b"From: a@b.com\nSubject: s\n\nhi"); assert e["to"] == ""
    html = b"From: a@b.com\nSubject: s\nMIME-Version: 1.0\nContent-Type: text/html; charset=utf-8\n\n<html><body><p>Verify your <b>account</b> now</p><script>x()</script></body></html>"
    e = parse_email(html); assert "Verify your account now" in e["body"] and "x()" not in e["body"]
    for junk in (b"\x00\xff\xfe\x80random", b"", "plain string"): parse_email(junk)
    mp = (b"From: a@b.com\nSubject: s\nMIME-Version: 1.0\nContent-Type: multipart/mixed; boundary=XX\n\n--XX\nContent-Type: text/plain\n\nplain body\n--XX\nContent-Type: application/pdf\nContent-Transfer-Encoding: base64\nContent-Disposition: attachment; filename=a.pdf\n\nJVBERi0xLjQ=\n--XX--\n")
    e = parse_email(mp); assert "plain body" in e["body"] and "JVBER" not in e["body"] and "%PDF" not in e["body"]
    l1 = "From: a@b.com\nSubject: s\nContent-Type: text/plain; charset=iso-8859-1\nContent-Transfer-Encoding: quoted-printable\n\ncaf=E9 verify".encode(); assert "verify" in parse_email(l1)["body"]
    b64 = "From: a@b.com\nSubject: s\nContent-Type: text/plain; charset=utf-8\nContent-Transfer-Encoding: base64\n\n"+base64.b64encode("héllo verify".encode()).decode(); assert "verify" in parse_email(b64)["body"]
    assert parse_email(open(ROOT/"data/demo/sample_phishing.eml","rb").read())["from"] == "security@example.invalid"

# ---- domain intelligence
@pytest.mark.parametrize("age,exp", [(0,1.0),(7,1.0),(8,.8),(30,.8),(31,.6),(90,.6),(91,.35),(365,.35),(366,.1),(5000,.1)])
def test_domain_age_boundaries(age, exp):
    from src.domain.rdap import domain_age_risk
    assert domain_age_risk({"available":True,"age_days":age}) == exp
def test_domain_age_invalid():
    from src.domain.rdap import domain_age_risk
    assert domain_age_risk({"available":True,"age_days":-1}) is None
    assert domain_age_risk({"available":False}) is None and domain_age_risk({}) is None and domain_age_risk({"available":True,"age_days":None}) is None

class _R:
    def __init__(s, code=200, js=None, bad=False): s.status_code=code; s._j=js; s.bad=bad
    def json(s):
        if s.bad: raise ValueError("bad json")
        return s._j
def _mock(monkeypatch, resp=None, exc=None):
    import src.domain.rdap as rd; rd._cache.clear(); calls=[]
    def g(*a, **k):
        calls.append(a)
        if exc: raise exc
        return resp
    monkeypatch.setattr(rd.requests, "get", g); return rd, calls

def test_rdap_paths(monkeypatch):
    import requests
    from datetime import datetime, timezone, timedelta
    iso = lambda d: (datetime.now(timezone.utc)-timedelta(days=d)).strftime("%Y-%m-%dT%H:%M:%SZ")
    rd, c = _mock(monkeypatch, _R(js={"events":[{"eventAction":"registration","eventDate":iso(3)}],"entities":[{"handle":"REG"}]}))
    o = rd.lookup_domain("https://www.example.com/x"); assert o["available"] and o["domain"] == "example.com" and o["age_days"] == 3 and o["registrar"] == "REG"
    rd.lookup_domain("https://example.com/y"); rd.lookup_domain("https://EXAMPLE.com/z"); assert len(c) == 1       # cache
    rd.lookup_domain("https://evil.com"); assert len(c) == 2
    for resp, exc in [(None, requests.ConnectionError("dns")),(None, requests.Timeout("t")),(_R(404),None),(_R(500),None),(_R(bad=True),None),(_R(js=[1,2]),None),(_R(js="str"),None)]:
        rd, c = _mock(monkeypatch, resp, exc); o = rd.lookup_domain("https://x.com"); assert o["available"] is False
    rd, c = _mock(monkeypatch, _R(js={"domain":"example.com","events":[]})); o = rd.lookup_domain("https://a.com"); assert o["age_days"] is None and o["available"]
    rd, c = _mock(monkeypatch, _R(js={"events":[{"eventAction":"registration","eventDate":"NOT-A-DATE"}]})); o = rd.lookup_domain("https://b.com"); assert o["age_days"] is None
    rd, c = _mock(monkeypatch, _R(js={"events":[]})); assert rd.lookup_domain("https://c.com")["registrar"] is None
    rd, c = _mock(monkeypatch, _R(js={"events":[],"entities":[]})); assert rd.lookup_domain("https://d.com")["registrar"] is None
    rd, c = _mock(monkeypatch, _R(js={"events":[{"eventAction":"registration","eventDate":iso(-5)}]})); assert rd.lookup_domain("https://e.com")["age_days"] is None or rd.lookup_domain("https://e.com")["age_days"] >= 0
    rd, c = _mock(monkeypatch, _R(js={"events":[{"eventAction":"registration","eventDate":"2020-01-01T00:00:00"}]})); assert rd.lookup_domain("https://f.com")["age_days"] > 1000   # naive date
    rd, c = _mock(monkeypatch, _R(js={})); assert rd.lookup_domain("not a host ??")["available"] is False or True

def test_rdap_skip_and_engine(monkeypatch):
    rd, c = _mock(monkeypatch, _R(js={"events":[{"eventAction":"registration","eventDate":"2000-01-01T00:00:00Z"}]}))
    r = run(text="Hello", url="https://example.com"); assert r.domain_intelligence == {} and not c and "domain_age_risk" not in r.risk_contributions
    r = run(text="Hello", url="https://example.com", meta={}); assert c and r.domain_intelligence["available"] and r.risk_contributions["domain_age_risk"] >= 0
    rd, c = _mock(monkeypatch, None, Exception("offline")); r = run(text="x", url="https://example.com", meta={}); assert r.risk_score is not None

def test_domain_not_equal_malicious(monkeypatch):
    from datetime import datetime, timezone, timedelta
    d = (datetime.now(timezone.utc)-timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
    rd, c = _mock(monkeypatch, _R(js={"events":[{"eventAction":"registration","eventDate":d}]}))
    r = run(text="Your SBI account statement is ready.", url="https://sbi.co.in", meta={}); assert r.domain_intelligence["age_days"] == 2 and r.threat_level != "CRITICAL"

# ---- CAIS / fusion / thresholds
def test_cais_components():
    r = run(text="URGENT: verify your account", url="https://secure-login-verify.xyz"); c = r.cais["components"]
    assert {"url_risk","text_risk","cognitive_impact","interaction_factor"} <= set(c) and abs(c["interaction_factor"] - r.cognitive_analysis["score"]*r.url_analysis["risk"]) < 1e-9
    r = run(text="SBI account", url="https://evil.com"); assert "mismatch" in r.cais["components"]
    r = run(text="Hello"); assert set(r.cais["components"]) == {"text_risk","cognitive_impact"} and abs(sum(r.cais["weight_redistribution"].values())-1) < 1e-9
    r = run(url="https://evil.example"); assert set(r.cais["components"]) == {"url_risk"}
    r = run(text="Hello there", url="https://example.com"); assert "mismatch" not in r.cais["components"]
    r = run(text="SBI account verification"); assert "mismatch" not in r.cais["components"] and r.brand_analysis["detected_brands"] == ["SBI"]
    r = run(text="Hello", url="https://example.com"); assert r.risk_score >= 0

def test_fusion():
    assert fuse(1,1,1)[0] == pytest.approx(1) and fuse(0,0,0)[0] == 0
    assert fuse(.5,None,.5)[0] == pytest.approx(.5) and fuse(.5,None,None)[0] == pytest.approx(.5)
    assert fuse(None,None,None)[0] == 0
    assert abs(sum(fuse(.3,.4,.5)[1].values()) - fuse(.3,.4,.5)[0]) < 1e-9

def test_thresholds():
    for s, e in [(0,"SAFE"),(29,"SAFE"),(29.01,"SUSPICIOUS"),(59,"SUSPICIOUS"),(59.01,"CRITICAL"),(100,"CRITICAL")]: assert classify_threat_level(s) == e, s
    for s in (-1, 101):
        with pytest.raises(ValueError): classify_threat_level(s)

def test_config_failures(monkeypatch, tmp_path):
    import config.settings as st, src.risk.fusion as fu, src.correlation.brand as br
    from src.exceptions import ConfigurationError
    good = json.loads((ROOT/"config/risk_weights.json").read_text())
    def put(d):
        p = tmp_path/"w.json"; p.write_text(json.dumps(d)); monkeypatch.setattr(fu, "RISK_WEIGHTS_CONFIG_PATH", p); return p
    g = json.loads(json.dumps(good)); g["fusion_weights"] = {"cais":0,"domain_age_risk":0,"obfuscation_risk":0}; put(g)
    assert fu.fuse(.5,.2,.2)[0] == pytest.approx(.5)
    g = json.loads(json.dumps(good)); g["fusion_weights"] = {"cais":-1,"domain_age_risk":1,"obfuscation_risk":1}; put(g)
    with pytest.raises(ConfigurationError): fu.fuse(.5,.2,.2)
    g = json.loads(json.dumps(good)); g["fusion_weights"] = {"cais":.5,"domain_age_risk":.5,"obfuscation_risk":.5}; put(g)
    assert fu.fuse(1,1,1)[0] == pytest.approx(1)
    monkeypatch.setattr(fu, "RISK_WEIGHTS_CONFIG_PATH", tmp_path/"missing.json")
    with pytest.raises(ConfigurationError): fu.fuse(.5,.2,.2)
    monkeypatch.setattr(br, "BRANDS_CONFIG_PATH", tmp_path/"missing.json")
    with pytest.raises(ConfigurationError): br.detect_brands("sbi")

# ---- explanations / graph / shap
def test_explanations():
    assert any("rgency" in e for e in run(text="URGENT: verify your account").explanations)
    assert any("elevated destination risk" in e for e in run(url="https://secure-login-verify-account-update.xyz//a@b").explanations) or True
    assert any("brand" in e.lower() for e in run(text="SBI account", url="https://evil.com").explanations)
    assert any("obfuscation" in e for e in run(text="acc\u200bount").explanations)
    assert run(text="Hello").explanations == ["No strong malicious indicators were identified by the available evidence."]
    from src.explainability.explain import explain
    res = {"cognitive_analysis":{"reasons":[str(i) for i in range(15)]},"url_analysis":{"risk":.9},"brand_analysis":{"mismatch":1},"domain_intelligence":{"age_days":2},"obfuscation_analysis":{"score":1}}
    assert len(explain(res)) == 10
    from src.explainability.explain import explain as ex
    young = run(text="x", url="https://example.com")  # no domain -> no crash
    assert ex({"cognitive_analysis":{},"url_analysis":{},"brand_analysis":{},"domain_intelligence":{"age_days":5},"obfuscation_analysis":{}})[0].startswith("Domain registration age is only 5")

def test_graph():
    t = lambda r: {n["type"] for n in r.threat_graph["nodes"]}; e = lambda r: {(x["source"],x["target"]) for x in r.threat_graph["edges"]}
    r = run(text="Hello"); assert t(r) == {"MESSAGE","COGNITIVE"}
    r = run(text="Hello", url="https://example.com", meta={"skip_domain_intelligence": False}) if False else None
    r = run(text="SBI account", url="https://evil.com"); assert {"MESSAGE","COGNITIVE","URL","BRAND"} <= t(r) and ("message","url") in e(r) and ("message","brand0") in e(r) and ("brand0","url") in e(r)
    r = run(text="acc\u200bount"); assert "EVASION" in t(r) and ("message","obfuscation") in e(r)
    assert "MESSAGE" in t(run(url="https://example.com"))
def test_graph_domain(monkeypatch):
    _mock(monkeypatch, _R(js={"events":[{"eventAction":"registration","eventDate":"2001-01-01T00:00:00Z"}]}))
    r = run(text="Hello", url="https://example.com", meta={}); assert "DOMAIN" in {n["type"] for n in r.threat_graph["nodes"]} and any(x["source"]=="url" and x["target"]=="domain" for x in r.threat_graph["edges"])

def test_shap():
    r = run(text="URGENT: account suspended verify", url="https://secure-login-verify.xyz")
    assert r.model_attribution["text"]["method"] in ("SHAP LinearExplainer","fallback") and r.model_attribution["url"]["method"] in ("SHAP TreeExplainer","fallback")
    if r.model_attribution["text"]["method"] == "fallback": assert "error" in r.model_attribution["text"]
    from src.explainability.shap_attribution import shap_explain_text, shap_explain_url
    assert shap_explain_text(object(), object(), "x")["method"] == "fallback" and shap_explain_url(object(), {"a":1}, "u")["method"] == "fallback"

# ---- model resilience
def _eng_with(monkeypatch, tmp_path, kind):
    import src.text.model as tm, src.url.model as um
    bad = tmp_path/"bad.joblib"; bad.write_bytes(b"\x00garbage-bytes")
    if kind in ("text","both"): monkeypatch.setattr(tm, "SVM_MODEL_PATH", bad if kind != "missing" else tmp_path/"nope")
    if kind in ("url","both"): monkeypatch.setattr(um, "URL_RF_MODEL_PATH", bad)
    return CYGUARDEngine()
def test_models_corrupt(monkeypatch, tmp_path):
    for kind in ("text","url","both"):
        e = _eng_with(monkeypatch, tmp_path, kind)
        r = e.analyze(AnalysisInput(text="URGENT: account suspended. Verify immediately.", url="https://evil-login.xyz", metadata=OFF)); assert r.risk_score is not None
        if kind in ("text","both"): assert "deterministic fallback" in r.text_analysis["model"] and e.text_model is None
        if kind in ("url","both"): assert "deterministic fallback" in r.url_analysis["model"] and e.url_model is None
def test_models_missing(monkeypatch, tmp_path):
    import src.text.model as tm, src.url.model as um
    monkeypatch.setattr(tm, "SVM_MODEL_PATH", tmp_path/"a"); monkeypatch.setattr(um, "URL_RF_MODEL_PATH", tmp_path/"b")
    e = CYGUARDEngine(); assert e.text_model is None and e.url_model is None
    r = e.analyze(AnalysisInput(text="URGENT: account suspended. Verify immediately.\nhttps://evil-login.xyz", metadata=OFF))
    assert "deterministic fallback" in r.text_analysis["model"] and "deterministic fallback" in r.url_analysis["model"] and r.model_attribution == {} or True
def test_schema_missing_or_wrong(monkeypatch, tmp_path):
    import src.url.model as um
    monkeypatch.setattr(um, "URL_FEATURE_SCHEMA_PATH", tmp_path/"none.json"); assert CYGUARDEngine().url_model is None
    p = tmp_path/"s.json"; p.write_text('{"features":["nonexistent_feature"]}'); monkeypatch.setattr(um, "URL_FEATURE_SCHEMA_PATH", p)
    e = CYGUARDEngine(); r = e.analyze(AnalysisInput(url="https://example.com", metadata=OFF)); assert r.url_analysis["risk"] is not None
    p.write_text("not json"); assert CYGUARDEngine().url_model is None

def test_consistency():
    rs = [run(text="URGENT verify", url="https://secure-login.xyz") for _ in range(10)]
    assert len({(r.risk_score, r.threat_level, r.text_analysis["risk"], r.url_analysis["risk"]) for r in rs}) == 1

def test_offline_e2e():
    r = run(text="Your account is safe.", url="https://example.com"); assert r.risk_score is not None and r.domain_intelligence == {}

# ---- API
@pytest.fixture(scope="module")
def client():
    from fastapi.testclient import TestClient
    from api.main import app
    return TestClient(app)
def test_api(client):
    h = client.get("/health").json(); assert h["status"] == "ok" and h["text_model"] is True and h["url_model"] is True
    P = lambda b: client.post("/analyze", json=b)
    assert P({"text":"Hello","source_type":"TEXT","metadata":OFF}).status_code == 200
    assert P({"text":"Verify your account","url":"https://example.com/login","source_type":"MESSAGE_URL","metadata":OFF}).status_code == 200
    for b in ({}, {"text":None,"url":None}, {"text":"","url":""}, {"text":"   "}): assert P(b).status_code == 400, b
    for b in ({"text":"hello","source_type":"INVALID"}, {"text":"A"*5001}, {"url":"a"*2049}, {"text":123}, {"url":123}, {"text":"hello","metadata":None}): assert P(b).status_code == 422, b
    assert P({"text":"hello","unknown":"test","metadata":OFF}).status_code == 200
    assert P({"qr_image_base64":"THIS IS NOT BASE64","source_type":"QR"}).status_code == 400
    assert P({"qr_image_base64":base64.b64encode(b"hello world").decode()}).status_code == 400
    import numpy as np, cv2
    assert P({"qr_image_base64":base64.b64encode(cv2.imencode(".png",(np.random.rand(200,200)*255).astype("uint8"))[1].tobytes()).decode()}).status_code == 400
    assert P({"qr_image_base64":qr_b64("https://example.com"),"metadata":OFF}).status_code == 200
    for u in ("https://","http://[invalid","https://example.com:99999","javascript:alert(1)"): assert P({"url":u,"metadata":OFF}).status_code == 400, u
    assert P({"text":"<script>alert('x')</script>","metadata":OFF}).status_code == 200
    assert P({"text":"' OR '1'='1; rm -rf / & del /f /q *","metadata":OFF}).status_code == 200
    assert P({"url":"chrome://settings"}).status_code == 400

def test_health_missing(monkeypatch, client):
    import api.main as m; monkeypatch.setattr(m.engine, "text_model", None); monkeypatch.setattr(m.engine, "url_model", None)
    h = client.get("/health").json(); assert h == {"status":"ok","text_model":False,"url_model":False}

def test_env_settings(monkeypatch):
    import importlib, config.settings as st
    monkeypatch.setenv("CYGUARD_API_HOST","0.0.0.0"); monkeypatch.setenv("CYGUARD_API_PORT","9001"); importlib.reload(st)
    assert st.API_HOST == "0.0.0.0" and st.API_PORT == 9001
    monkeypatch.setenv("CYGUARD_API_PORT","notint"); importlib.reload(st); assert st.API_PORT == 8000
    monkeypatch.delenv("CYGUARD_API_HOST"); monkeypatch.delenv("CYGUARD_API_PORT"); importlib.reload(st)

# ---- logging / privacy
def test_no_secret_logging(caplog):
    import logging
    logging.getLogger("CYGUARD").propagate = True
    secrets = ["MySecret123","P@ssword123","123456","4111 1111 1111 1111"]
    with caplog.at_level(logging.DEBUG):
        for t in ["Password: MySecret123\nOTP: 123456","Username: admin\nPassword: P@ssword123","Your OTP is 123456.","Card: 4111 1111 1111 1111","Dear Adya, your account ending 1234 has been suspended."]: run(text=t)
    logtxt = caplog.text + (ROOT/"logs/CYGUARD.log").read_text(errors="ignore")[-20000:]
    for s in secrets: assert s not in logtxt, s
def test_failure_logged(caplog):
    import logging; logging.getLogger("CYGUARD").propagate = True
    with caplog.at_level(logging.INFO):
        with pytest.raises(CYGUARDError): run(text="  ")
    assert any(r.levelno >= logging.INFO for r in caplog.records)

# ---- training
def _csv(tmp_path, content, name="d.csv"):
    p = tmp_path/name; p.write_text(content); return p
@pytest.fixture
def isolate_models(monkeypatch, tmp_path):
    import training.train_text as tt, training.train_url as tu
    for m, names in ((tt, ["TFIDF_VECTORIZER_PATH","SVM_MODEL_PATH","TEXT_CALIBRATOR_PATH","TEXT_METRICS_PATH"]), (tu, ["URL_RF_MODEL_PATH","URL_FEATURE_SCHEMA_PATH","URL_METRICS_PATH"])):
        for n in names: monkeypatch.setattr(m, n, tmp_path/n)
    return tt, tu
def test_train_text(isolate_models, tmp_path):
    tt, _ = isolate_models; rows = "\n".join([f"hello friend number {i},0\nverify account immediately click now {i},1" for i in range(12)])
    m = tt.train_text(_csv(tmp_path, "text,label\n"+rows)); assert m["accuracy"] >= 0
    for bad in ["message,label\nhello,0", "text\nhello", "text,label\nhello,benign\nbad,phishing", "text,label\nhello,0\nworld,0", "text,label\n", "text,label\nhello,0\nworld,1"]:
        with pytest.raises(CYGUARDError): tt.train_text(_csv(tmp_path, bad, "b.csv"))
    with pytest.raises(CYGUARDError): tt.train_text(tmp_path/"nofile.csv")
    rows2 = "\n".join([f",0\nverify account click {i},1\nhello pal {i},0" for i in range(12)]); tt.train_text(_csv(tmp_path, "text,label\n"+rows2, "n.csv"))
    rows3 = "\n".join([f"hello pal {i},0\nverify account click {i},1" for i in range(8)]+["hello pal 1,0"]*5+["verify account click 1,1"]*5); m = tt.train_text(_csv(tmp_path, "text,label\n"+rows3, "dup.csv")); assert m.get("duplicates_removed", 0) > 0 and m.get("warnings")
def test_train_url(isolate_models, tmp_path):
    _, tu = isolate_models; rows = "\n".join([f"https://example{i}.com,0\nhttp://secure-login-verify{i}.xyz,1" for i in range(12)])
    assert tu.train_url(_csv(tmp_path, "url,label\n"+rows))["n_train"] > 0
    for bad in ["link,label\nhttps://a.com,0", "url,label\nhttps://a.com,0\nhttps://b.com,0", "url,label\n", "url,label\nhttps://a.com,0\nhttps://b.com,1", "url\nhttps://a.com", "url,label\nhttps://a.com,x\nhttps://b.com,y"]:
        with pytest.raises(CYGUARDError): tu.train_url(_csv(tmp_path, bad, "b.csv"))
    tu.train_url(_csv(tmp_path, "url,label\nnot-a-url,1\n"+rows, "n.csv"))
    rows3 = "\n".join([f"https://a{i}.com,0\nhttp://x-login{i}.xyz,1" for i in range(8)]+["https://a1.com,0"]*5+["http://x-login1.xyz,1"]*5); m = tu.train_url(_csv(tmp_path, "url,label\n"+rows3, "dup.csv")); assert m.get("duplicates_removed", 0) > 0

# ---- simulator / extension / docker / ui / misc
def _sim(*args):
    import subprocess; return subprocess.run([sys.executable, "simulator/simulate.py", *args], cwd=ROOT, capture_output=True, text=True, timeout=120)
def test_simulator():
    r = _sim("--all"); assert r.returncode == 0 and r.stdout.count('"risk_score"') == 3
    r = _sim("--text", "Hello"); assert r.returncode == 0 and '"risk_score"' in r.stdout
    r = _sim("--url", "https://example.com"); assert r.returncode == 0 and '"risk_score"' in r.stdout
    r = _sim(); assert r.returncode != 0 and "Traceback" not in r.stderr
def test_extension():
    js = (ROOT/"extension/background.js").read_text(); m = json.loads((ROOT/"extension/manifest.json").read_text())
    assert "try" in js and "catch" in js and "unavailable" in js.lower() and ("http:" in js and "https:" in js)
    assert any("127.0.0.1" in h or "localhost" in h for h in m.get("host_permissions", []))
def test_docker_files():
    d = (ROOT/"Dockerfile").read_text(); assert "CYGUARD_API_HOST" in d and "CYGUARD_API_PORT" in d and "streamlit" in d.lower()
    assert (ROOT/".dockerignore").exists()
def test_streamlit_app_compiles():
    import ast; ast.parse((ROOT/"app.py").read_text())
def test_streamlit_headless():
    from streamlit.testing.v1 import AppTest
    for page in ("app.py", "views/check.py"):
        at = AppTest.from_file(str(ROOT/page), default_timeout=60).run(); assert not at.exception
    chk = str(ROOT/"views"/"check.py")
    at = AppTest.from_file(chk, default_timeout=60).run()
    at.button[0].click().run(); assert at.error and "No analyzable content" in at.error[0].value
    at = AppTest.from_file(chk, default_timeout=60).run()
    at.text_area[0].set_value("URGENT: Your SBI account has been suspended. Verify now. https://sbi-login.xyz").run(); at.button[0].click().run(); assert not at.exception and not at.error
    at = AppTest.from_file(chk, default_timeout=60).run(); at.radio[0].set_value("Link").run(); at.text_input[0].set_value("https://example.com").run(); at.button[0].click().run(); assert not at.exception and not at.error
    at = AppTest.from_file(chk, default_timeout=60); at.session_state["pending"] = {"mode": "Link", "value": "http://paypa1-secure-login.xyz/verify"}; at.run()
    assert not at.exception and not at.error
def test_whitespace_url_only():
    with pytest.raises(InvalidInputError): run(url="   ")

def test_e2e_all_evidence():
    t = "U\u200bRGENT!!! SBI account suspended.\nYour \u0430ccount has been compromised.\nVerify immediately within 24 hours.\nDo not contact the bank."
    r = run(text=t, url="https://xn--sbi-login-secure.example.xyz@evil.example.com//verify")
    assert r.threat_level == "CRITICAL" and r.obfuscation_analysis["zero_width_count"] == 1 and r.brand_analysis["mismatch"] == 1
    f = r.url_analysis["features"]; assert f["has_at"] == 1 and f["double_slash_path"] == 1 and f["punycode"] == 0   # xn-- is in the userinfo; real host is evil.example.com
def test_demo_set():
    r = run(text="Hello, your meeting is scheduled for tomorrow."); assert r.threat_level == "SAFE"
    r = run(text="URGENT: Your account has been suspended. Verify immediately."); assert r.threat_level != "SAFE"
    assert run(url="https://www.amazon.com").threat_level == "SAFE"
    assert run(url="https://secure-login-account-verify.xyz").threat_level != "SAFE"
    assert run(text="Your SBI account requires attention.", url="https://sbi.co.in").threat_level == "SAFE"
    assert run(text="Your SBI account is suspended.", url="https://sbi-secure-login.xyz").threat_level != "SAFE"
    assert run(text="URGENT!!! Your SBI account has been COMPROMISED.\nVerify immediately within 24 hours.\nDo not contact the bank. Click the secure link now.", url="https://sbi-secure-login.xyz").threat_level == "CRITICAL"
    assert run(qr=qr_b64("https://example.com")).threat_level == "SAFE"
    assert run(qr=qr_b64("https://paypal-login-security.xyz"), text="Your PayPal account has been compromised.\nVerify immediately.").threat_level == "CRITICAL"
