import joblib
from src.exceptions import ModelNotTrainedError
from src.text.cognitive import cognitive_analysis
from config.settings import TFIDF_VECTORIZER_PATH,SVM_MODEL_PATH
class TextModel:
    def __init__(self):
        if not (TFIDF_VECTORIZER_PATH.exists() and SVM_MODEL_PATH.exists()): raise ModelNotTrainedError("Text model missing. Run: python training/train_all.py")
        try: self.vec=joblib.load(TFIDF_VECTORIZER_PATH); self.model=joblib.load(SVM_MODEL_PATH)
        except Exception as e: raise ModelNotTrainedError(f"Text model unreadable/corrupt ({type(e).__name__}). Re-run: python training/train_all.py") from e
    def predict(self,text):
        x=self.vec.transform([text]); p=float(self.model.predict_proba(x)[0,1])
        return {"risk":p,"label":int(p>=0.5),"model":"TF-IDF + Linear SVM + probability calibration"}
def heuristic_text_risk(text):
    """Deterministic fallback used only when no trained model is available. Driven by the cognitive
    score (several distinct cue categories), not by a single keyword like 'account' or 'verify'."""
    c=cognitive_analysis(text)["score"]
    return min(1.0,2.2*c)
