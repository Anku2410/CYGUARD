import pandas as pd,json,joblib
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score,precision_score,recall_score,f1_score,roc_auc_score,confusion_matrix
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from config.settings import *
from training._data import load_labeled
from src.exceptions import InvalidInputError
from src.url.features import extract_url_features
def train_url(path=DEMO_DATA_DIR/"url_demo.csv"):
    df,rep=load_labeled(path,"url"); features=list(extract_url_features("http://example.com").keys())
    X=pd.DataFrame([extract_url_features(u) for u in df.url])[features]; y=df.label.astype(int)
    xt,xv,yt,yv=train_test_split(X,y,test_size=.25,stratify=y,random_state=RANDOM_SEED)
    model=RandomForestClassifier(n_estimators=300,max_depth=12,class_weight="balanced",random_state=RANDOM_SEED,n_jobs=-1); model.fit(xt,yt)
    p=model.predict_proba(xv)[:,1]; pred=(p>=.5).astype(int)
    metrics={"accuracy":accuracy_score(yv,pred),"precision":precision_score(yv,pred,zero_division=0),"recall":recall_score(yv,pred,zero_division=0),"f1":f1_score(yv,pred,zero_division=0),"roc_auc":(float(roc_auc_score(yv,p)) if yv.nunique()>1 else None),"confusion_matrix":confusion_matrix(yv,pred).tolist(),"dataset":Path(path).name,**{k:v for k,v in rep.items()},"n_train":len(yt),"n_test":len(yv)}
    joblib.dump(model,URL_RF_MODEL_PATH); URL_FEATURE_SCHEMA_PATH.write_text(json.dumps({"features":features},indent=2)); URL_METRICS_PATH.write_text(json.dumps(metrics,indent=2))
    return metrics
if __name__=="__main__": print(json.dumps(train_url(),indent=2))
