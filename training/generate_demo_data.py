"""Deterministic SYNTHETIC training-data generator (seed 42). Real-world accuracy is NOT implied by metrics on this data;
replace data/demo/*.csv with a real labelled corpus for production use."""
import random,sys
from pathlib import Path
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
R=random.Random(42)
BR=["SBI","PayPal","Amazon","Google","Microsoft","Apple","Netflix","Binance","Chase","HDFC Bank","ICICI Bank"]
URG=["URGENT:","Act now.","Immediate action required.","Respond within 24 hours.","This is your last chance.","Final notice."]
FEAR=["Your {b} account has been suspended.","Unauthorized activity detected on your {b} account.","Your {b} account has been compromised.","Your {b} account will be closed.","Legal action will be taken against you.","We noticed unusual activity on your {b} account."]
ACT=["Verify your account immediately.","Click the link below to confirm your identity.","Login now to restore access.","Update your password using the secure link.","Submit your card details to avoid closure.","Scan the QR code to verify."]
ISO=["Do not contact customer support.","Do not call the bank.","Keep this confidential.","Only use this link.","Do not tell anyone."]
REW=["Congratulations! You have won a {b} prize.","You are eligible for a cashback bonus from {b}.","Claim your free gift now.","You are our lucky winner."]
AUTH=["{b} Security Team","Official notice from the {b} compliance department","{b} Administrator"]
def phish():
    parts=[]
    if R.random()<.6: parts.append(R.choice(URG))
    b=R.choice(BR)
    if R.random()<.7: parts.append(R.choice(AUTH).format(b=b)+":")
    parts.append(R.choice(FEAR+REW).format(b=b))
    parts.append(R.choice(ACT))
    if R.random()<.35: parts.append(R.choice(ISO))
    if R.random()<.3: parts.append(R.choice(URG))
    s=" ".join(parts)
    if R.random()<.3: s=s.upper()
    if R.random()<.3: s+="!!!"
    return s
BEN_A=["Hello","Hi","Dear team","Good morning","Hey"]
BEN_B=["your meeting is scheduled for tomorrow at {t}","your order has been shipped and will arrive on Friday","the report is attached for your review","lunch at {t}?","thanks for your help yesterday","the {b} invoice for last month is ready in your dashboard","your password was successfully updated, no action is required","a new login to your {b} account was detected from your usual device; no action needed","the bank has announced a new branch timing","we discussed the verification process in the audit meeting","your {b} order has been confirmed","happy birthday! see you at the party","please review the security policy document by next week","the weather looks great for the trip","reminder: dentist appointment at {t}","your subscription renewed successfully, receipt attached","class notes for chapter {n} are uploaded","the project deadline moved to next Monday","we verified the figures in the spreadsheet and they match","your account statement for the month is available in the app"]
def benign():
    s=f"{R.choice(BEN_A)}, {R.choice(BEN_B).format(t=R.choice(['9 am','3 pm','noon','5:30 pm']),b=R.choice(BR),n=R.randint(1,12))}."
    if R.random()<.25: s+=" "+R.choice(["Thanks!","Regards, Priya","Best, Rahul","See you soon."])
    return s
def text_rows(n=300):
    rows=set()
    while len(rows)<n: rows.add((phish(),1))
    while len(rows)<2*n: rows.add((benign(),0))
    return list(rows)
GOOD=["amazon.com","google.com","microsoft.com","apple.com","paypal.com","netflix.com","sbi.co.in","chase.com","hdfcbank.com","icicibank.com","wikipedia.org","github.com","stackoverflow.com","nytimes.com","bbc.co.uk","python.org","mozilla.org","openai.com","reddit.com","linkedin.com","medium.com","nasa.gov","mit.edu","iitb.ac.in","flipkart.com","zomato.com","irctc.co.in","coursera.org","khanacademy.org","spotify.com"]
GP=["","","/","/about","/products/item-"+"{n}","/news/2025/{n}","/help/contact","/search?q=python","/docs/guide","/orders/{n}","/blog/post-{n}","/account/settings","/login","/support"]
TLD=["xyz","top","tk","ml","click","cfd","icu","online","site","ga"]; W=["secure","login","verify","account","update","bank","wallet","payment","signin","confirm","support","auth","unlock"]
def rnd(k): return "".join(R.choice("abcdefghijklmnopqrstuvwxyz0123456789") for _ in range(k))
def good_url():
    d=R.choice(GOOD); pre=R.choice(["https://","https://www.","https://","http://"]); sub=R.choice(["","","","mail.","docs.","shop."]) if not pre.endswith("www.") else ""
    return pre+sub+d+R.choice(GP).format(n=R.randint(1,99999))
def bad_url():
    k=R.randint(0,9); br=R.choice(["sbi","paypal","amazon","google","microsoft","apple","netflix","binance","chase","hdfc","icici"]); ws=R.sample(W,R.randint(1,3)); sch=R.choice(["http://","https://","http://"])
    if k==0: return f"{sch}{br}-{'-'.join(ws)}.{R.choice(TLD)}/{R.choice(W)}"
    if k==1: return f"{sch}{'.'.join(ws)}.{br}.com.{rnd(6)}.{R.choice(TLD)}/{R.choice(W)}"
    if k==2: return f"http://{R.randint(11,223)}.{R.randint(0,255)}.{R.randint(0,255)}.{R.randint(1,254)}/{R.choice(W)}/{R.choice(W)}"
    if k==3: return f"{sch}{br}.com@{rnd(8)}-{R.choice(W)}.{R.choice(TLD)}/{R.choice(W)}"
    if k==4: return f"{sch}xn--{rnd(7)}-{rnd(3)}.{R.choice(TLD)}/{R.choice(W)}"
    if k==5: return f"{sch}{rnd(14)}.{R.choice(TLD)}/{R.choice(W)}?id={rnd(10)}&session={rnd(12)}"
    if k==6: return f"{sch}{R.choice(W)}-{br}-{R.choice(W)}.com//{R.choice(W)}//{R.choice(W)}"
    if k==7: return f"{sch}{br}{R.randint(10,9999)}.{R.choice(TLD)}/{R.choice(W)}/{R.choice(W)}.php"
    if k==8: return f"{sch}{'-'.join(ws)}-{rnd(5)}.{R.choice(['com','net','info'])}/{R.choice(W)}"
    return f"{sch}{br}.{R.choice(W)}.{rnd(7)}.{R.choice(TLD)}"
def url_rows(n=400):
    rows=set()
    while len(rows)<n: rows.add((bad_url(),1))
    tries=0
    while len(rows)<2*n and tries<50000: rows.add((good_url(),0)); tries+=1
    return list(rows)
if __name__=="__main__":
    d=ROOT/"data/demo"
    t=pd.concat([pd.read_csv(d/"text_seed.csv"),pd.DataFrame(text_rows(),columns=["text","label"])]).sample(frac=1,random_state=42)
    u=pd.concat([pd.read_csv(d/"url_seed.csv"),pd.DataFrame(url_rows(),columns=["url","label"])]).sample(frac=1,random_state=42)
    t.to_csv(d/"text_demo.csv",index=False); u.to_csv(d/"url_demo.csv",index=False); print(len(t),len(u))
