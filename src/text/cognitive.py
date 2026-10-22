import re
CATEGORIES={
"urgency":["urgent","immediately","right now","within 24 hours","act now","expires","last chance","as soon as possible"],
"fear":["suspend","blocked","compromised","fraud","unauthorized","legal action","penalty","locked","security alert","will be closed","unusual activity"],
"authority":["bank security","security team","administrator","compliance","official","government","support team","hr department","account department"],
"action_pressure":["verif","confirm","click","login","log in","sign in","reset","updat","submit","scan","download","open"],
"isolation":["do not contact","don't contact","do not call","only use this link","keep this confidential","do not tell"],
"reward":["winner","prize","bonus","refund","cashback","reward","free gift"]
}
def cognitive_analysis(text):
    t=text.lower(); hits={}
    for cat,words in CATEGORIES.items():
        hits[cat]=[w for w in words if re.search(r"(?<![a-z0-9])"+re.escape(w),t)]   # word-start match: verify/verified/verification, not "reverify"
    intensity={}
    for k,v in hits.items(): intensity[k]=min(1,len(v)/3)
    # linguistic pressure beyond exact keywords
    exclam=min(text.count("!"),3)/3
    caps=sum(1 for w in re.findall(r"\b[A-Z]{3,}\b",text))/max(1,len(re.findall(r"\b\w+\b",text)))
    intensity["format_pressure"]=min(1,0.5*exclam+0.5*caps)
    score=min(1,0.22*intensity["urgency"]+0.20*intensity["fear"]+0.18*intensity["authority"]+
              0.18*intensity["action_pressure"]+0.12*intensity["isolation"]+0.05*intensity["reward"]+0.05*intensity["format_pressure"])
    reasons=[]
    for k,v in hits.items():
        if v: reasons.append(f"{k.replace('_',' ').title()} cues: {', '.join(v[:4])}")
    return {"score":round(score,4),"signals":intensity,"matched_terms":hits,"reasons":reasons}
