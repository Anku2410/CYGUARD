def explain(result):
    out=[]
    c=result["cognitive_analysis"]; u=result["url_analysis"]; b=result["brand_analysis"]; d=result["domain_intelligence"]; o=result["obfuscation_analysis"]
    out.extend(c.get("reasons",[]))
    if (u.get("risk") or 0)>=.6: out.append("The URL analysis indicates an elevated destination risk.")
    if (b.get("mismatch") or 0)>0: out.append("A mentioned brand does not match the configured legitimate destination domains.")
    if d.get("age_days") is not None and d["age_days"]<=30: out.append(f"Domain registration age is only {d['age_days']} days.")
    if o.get("score",0)>0: out.append("Unicode/obfuscation indicators were detected and normalized before analysis.")
    if not out: out.append("No strong malicious indicators were identified by the available evidence.")
    return out[:10]
