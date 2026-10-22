import json,joblib,pandas as pd
from src.exceptions import ModelNotTrainedError
from config.settings import URL_RF_MODEL_PATH,URL_FEATURE_SCHEMA_PATH
from src.url.features import extract_url_features
class URLModel:
    def __init__(self):
        if not (URL_RF_MODEL_PATH.exists() and URL_FEATURE_SCHEMA_PATH.exists()): raise ModelNotTrainedError("URL model missing. Run: python training/train_all.py")
        try:
            self.model=joblib.load(URL_RF_MODEL_PATH); self.features=list(json.loads(URL_FEATURE_SCHEMA_PATH.read_text(encoding="utf-8"))["features"])
        except Exception as e: raise ModelNotTrainedError(f"URL model/schema unreadable ({type(e).__name__}). Re-run: python training/train_all.py") from e
        # validate schema against the feature extractor so a bad schema degrades to the heuristic instead of failing per request
        known=set(extract_url_features("http://example.com"))
        if not self.features or any(f not in known for f in self.features): raise ModelNotTrainedError("URL feature schema does not match the feature extractor.")
    def predict(self,url):
        f=extract_url_features(url); x=pd.DataFrame([[f[k] for k in self.features]],columns=self.features)
        p=float(self.model.predict_proba(x)[0,1])
        return {"risk":p,"label":int(p>=0.5),"features":f,"model":"Random Forest URL classifier"}
