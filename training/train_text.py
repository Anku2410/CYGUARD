import pandas as pd, json, joblib
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import accuracy_score,precision_score,recall_score,f1_score,roc_auc_score,confusion_matrix
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from config.settings import *
from training._data import load_labeled
def train_text(path=DEMO_DATA_DIR/"text_demo.csv"):
    df,rep=load_labeled(path,"text"); xtr,xte,ytr,yte=train_test_split(df.text,df.label,test_size=.25,stratify=df.label,random_state=RANDOM_SEED)
    vec=TfidfVectorizer(lowercase=True,ngram_range=(1,2),min_df=1,sublinear_tf=True,max_features=20000)
    a=vec.fit_transform(xtr); b=vec.transform(xte)
    base=LinearSVC(class_weight="balanced",random_state=RANDOM_SEED)
    model=CalibratedClassifierCV(base,cv=max(2,min(3,int(ytr.value_counts().min()))),method="sigmoid"); model.fit(a,ytr)
    p=model.predict_proba(b)[:,1]; pred=(p>=.5).astype(int)
    metrics={"accuracy":accuracy_score(yte,pred),"precision":precision_score(yte,pred,zero_division=0),"recall":recall_score(yte,pred,zero_division=0),"f1":f1_score(yte,pred,zero_division=0),"roc_auc":(float(roc_auc_score(yte,p)) if yte.nunique()>1 else None),"confusion_matrix":confusion_matrix(yte,pred).tolist(),"dataset":Path(path).name,**{k:v for k,v in rep.items()},"n_train":len(ytr),"n_test":len(yte),"note":"demo seed dataset; not a real-world benchmark"}
    joblib.dump(vec,TFIDF_VECTORIZER_PATH); joblib.dump(model,SVM_MODEL_PATH); joblib.dump(model,TEXT_CALIBRATOR_PATH); TEXT_METRICS_PATH.write_text(json.dumps(metrics,indent=2))
    return metrics
if __name__=="__main__": print(json.dumps(train_text(),indent=2))
