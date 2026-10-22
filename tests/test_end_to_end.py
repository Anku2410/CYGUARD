import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.preprocessing.normalizer import normalize_text,extract_urls
from src.url.features import extract_url_features
from src.text.cognitive import cognitive_analysis
from src.correlation.brand import brand_domain_analysis
from src.risk.fusion import fuse
def test_deobfuscation():
    r=normalize_text("acc\u200bount аlert"); assert r.zero_width_count==1 and r.homoglyph_count>=1 and "account" in r.normalized.lower()
def test_url_features():
    f=extract_url_features("https://secure-login-bank.example.xyz/a"); assert f["subdomain_count"]>=0 and f["entropy"]>=0
def test_url_extraction(): assert extract_urls("visit https://example.com/login now")[0].startswith("https://")
def test_cognitive(): assert cognitive_analysis("URGENT: account suspended. Verify immediately!")["score"]>0
def test_brand_mismatch(): assert brand_domain_analysis("SBI security","https://fake-sbi-login.xyz")["mismatch"]==1
def test_fusion_missing_signal_redistributes(): s,_=fuse(.5,None,.5); assert abs(s-.5)<1e-9
