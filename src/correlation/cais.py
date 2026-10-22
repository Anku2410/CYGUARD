from config.settings import load_weights,RISK_WEIGHTS_CONFIG_PATH
def compute_cais(text_risk,url_risk,mismatch,cognitive):
    w=load_weights(RISK_WEIGHTS_CONFIG_PATH,"cais_weights")
    parts={"url_risk":url_risk if url_risk is not None else None,"text_risk":text_risk if text_risk is not None else None,
           "mismatch":mismatch if mismatch is not None else None,"cognitive_impact":cognitive if cognitive is not None else None}
    # Evidence-aware redistribution: absent artifacts do not count as zero evidence.
    if text_risk is None: parts["cognitive_impact"]=None
    if url_risk is None: parts["mismatch"]=None
    interaction=(cognitive*url_risk) if cognitive is not None and url_risk is not None else None
    parts["interaction_factor"]=interaction
    avail={k:v for k,v in parts.items() if v is not None}
    total=sum(w.get(k,0) for k in avail)
    if total<=0: return {"score":0.0,"components":avail,"weight_redistribution":{}}
    score=sum((w.get(k,0)/total)*v for k,v in avail.items())
    return {"score":score,"components":avail,"weight_redistribution":{k:w.get(k,0)/total for k in avail}}
