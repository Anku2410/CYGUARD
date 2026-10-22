from pathlib import Path
import json, os
def _env_int(name,default):
    try: return int(os.getenv(name,str(default)))
    except (TypeError,ValueError): return default
BASE_DIR=Path(__file__).resolve().parent.parent
DATA_DIR=BASE_DIR/"data"; RAW_DATA_DIR=DATA_DIR/"raw"; PROCESSED_DATA_DIR=DATA_DIR/"processed"; DEMO_DATA_DIR=DATA_DIR/"demo"
MODELS_DIR=BASE_DIR/"models"; TEXT_MODEL_DIR=MODELS_DIR/"text"; URL_MODEL_DIR=MODELS_DIR/"url"; LOGS_DIR=BASE_DIR/"logs"
for d in (RAW_DATA_DIR,PROCESSED_DATA_DIR,DEMO_DATA_DIR,TEXT_MODEL_DIR,URL_MODEL_DIR,LOGS_DIR): d.mkdir(parents=True,exist_ok=True)
TFIDF_VECTORIZER_PATH=TEXT_MODEL_DIR/"tfidf_vectorizer.joblib"; SVM_MODEL_PATH=TEXT_MODEL_DIR/"svm_model.joblib"
TEXT_CALIBRATOR_PATH=TEXT_MODEL_DIR/"text_calibrator.joblib"; TEXT_METRICS_PATH=TEXT_MODEL_DIR/"metrics.json"
URL_RF_MODEL_PATH=URL_MODEL_DIR/"random_forest.joblib"; URL_FEATURE_SCHEMA_PATH=URL_MODEL_DIR/"url_feature_schema.json"; URL_METRICS_PATH=URL_MODEL_DIR/"metrics.json"
BRANDS_CONFIG_PATH=BASE_DIR/"config/brands.json"; RISK_WEIGHTS_CONFIG_PATH=BASE_DIR/"config/risk_weights.json"
MAX_TEXT_LENGTH=5000; MAX_URL_LENGTH=2048; MAX_URLS_ANALYZED=5; MAX_QR_PIXELS=25_000_000; MAX_QR_IMAGE_SIZE_MB=5; ALLOWED_QR_IMAGE_TYPES={"png","jpg","jpeg","webp"}
RDAP_TIMEOUT_SECONDS=4; RDAP_CACHE_TTL_SECONDS=86400; RANDOM_SEED=42
RISK_THRESHOLDS={"SAFE_MAX":29,"SUSPICIOUS_MAX":59}
API_HOST=os.getenv("CYGUARD_API_HOST","127.0.0.1"); API_PORT=_env_int("CYGUARD_API_PORT",8000); LOG_LEVEL=os.getenv("CYGUARD_LOG_LEVEL","INFO")
def load_json(path):
    """Load a JSON config file; any problem becomes a ConfigurationError (never a raw crash)."""
    from src.exceptions import ConfigurationError
    try: return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError as e: raise ConfigurationError(f"Configuration file missing: {Path(path).name}") from e
    except (OSError,ValueError) as e: raise ConfigurationError(f"Configuration file unreadable/invalid: {Path(path).name}") from e
def load_weights(path,section):
    """Return validated, non-negative numeric weights for a section of risk_weights.json."""
    from src.exceptions import ConfigurationError
    w=load_json(path).get(section) if isinstance(load_json(path),dict) else None
    if not isinstance(w,dict) or not w: raise ConfigurationError(f"risk_weights.json: section '{section}' missing")
    for k,v in w.items():
        if isinstance(v,bool) or not isinstance(v,(int,float)) or v!=v or v<0: raise ConfigurationError(f"risk_weights.json: weight '{section}.{k}' must be a non-negative number")
    return w
def classify_threat_level(score):
    if not 0<=score<=100: raise ValueError("risk score must be 0..100")
    if score<=RISK_THRESHOLDS["SAFE_MAX"]: return "SAFE"
    if score<=RISK_THRESHOLDS["SUSPICIOUS_MAX"]: return "SUSPICIOUS"
    return "CRITICAL"
