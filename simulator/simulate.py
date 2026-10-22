import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.pipeline.engine import CYGUARDEngine
from src.schemas import AnalysisInput,SourceType
from src.exceptions import CYGUARDError
examples=[
("Your SBI account has been suspended. Verify immediately.","https://sbi-secure-account-login.xyz"),
("Your package has been delivered. Thank you.","https://www.amazon.com"),
("URGENT: unauthorized login detected. Confirm your account within 24 hours.","http://verify-account-security-login.xyz")]
def main(argv=None):
    p=argparse.ArgumentParser(description="CYGUARD attack simulator"); p.add_argument("--text"); p.add_argument("--url"); p.add_argument("--all",action="store_true")
    p.add_argument("--offline",action="store_true",help="skip RDAP domain lookups"); a=p.parse_args(argv)
    if not (a.all or a.text or a.url): p.error("provide --text, --url, or --all")
    eng=CYGUARDEngine(); items=examples if a.all else [(a.text,a.url)]; rc=0
    for t,u in items:
        try:
            r=eng.analyze(AnalysisInput(text=t,url=u,source_type=SourceType.SIMULATOR,metadata={"skip_domain_intelligence":a.offline}))
            print(json.dumps(r.model_dump(mode="json"),indent=2))
        except CYGUARDError as e: print(f"ERROR: {e}",file=sys.stderr); rc=1
    return rc
if __name__=="__main__": sys.exit(main())
