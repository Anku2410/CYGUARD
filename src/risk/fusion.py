from config.settings import load_weights,RISK_WEIGHTS_CONFIG_PATH
def fuse(cais,domain_age,obfuscation):
    """Evidence-aware fusion: absent signals (None) are removed and weights renormalised."""
    w=load_weights(RISK_WEIGHTS_CONFIG_PATH,"fusion_weights")
    vals={"cais":cais,"domain_age_risk":domain_age,"obfuscation_risk":obfuscation}
    avail={k:v for k,v in vals.items() if v is not None}
    if not avail: return 0.0,{}
    total=sum(w.get(k,0) for k in avail)
    if total<=0:   # degenerate configuration -> fall back to CAIS alone
        c=cais if cais is not None else 0.0
        return c,{"cais":c}
    return sum((w.get(k,0)/total)*v for k,v in avail.items()),{k:(w.get(k,0)/total)*v for k,v in avail.items()}
