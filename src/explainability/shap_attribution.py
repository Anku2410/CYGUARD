def shap_explain_text(model,vectorizer,text):
    try:
        import shap
        base=model
        if hasattr(model,"calibrated_classifiers_"):
            base=model.calibrated_classifiers_[0].estimator
        x=vectorizer.transform([text]).toarray()
        explainer=shap.LinearExplainer(base,x)
        vals=explainer.shap_values(x)
        if hasattr(vals,"ndim") and vals.ndim>1: vals=vals[0]
        vals=list(vals)
        names=vectorizer.get_feature_names_out()
        pairs=sorted(zip(names,vals),key=lambda z:abs(float(z[1])),reverse=True)[:12]
        return {"method":"SHAP LinearExplainer","features":[{"feature":n,"contribution":float(v)} for n,v in pairs]}
    except Exception as e: return {"method":"fallback","error":str(e)}
def shap_explain_url(model,features,url,schema=None):
    try:
        import shap, pandas as pd
        cols=list(schema) if schema else list(features.keys())
        X=pd.DataFrame([[features[k] for k in cols]],columns=cols)
        explainer=shap.TreeExplainer(model)
        vals=explainer.shap_values(X)
        if isinstance(vals,list): vals=vals[1][0]
        elif getattr(vals,"ndim",1)==3: vals=vals[0,:,1]
        elif getattr(vals,"ndim",1)>1: vals=vals[0]
        pairs=sorted(zip(cols,vals),key=lambda z:abs(float(z[1])),reverse=True)[:12]
        return {"method":"SHAP TreeExplainer","features":[{"feature":n,"contribution":float(v)} for n,v in pairs]}
    except Exception as e: return {"method":"fallback","error":str(e)}
