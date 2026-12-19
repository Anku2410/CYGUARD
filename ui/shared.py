"""State and data shared by every page."""
import json
import streamlit as st
from src.pipeline.engine import CYGUARDEngine
from src.logging_config import get_logger

log = get_logger(__name__)


def _rebuild_url_model_in_memory():
    import pandas as pd
    from sklearn.model_selection import train_test_split
    from sklearn.ensemble import RandomForestClassifier
    from config.settings import DEMO_DATA_DIR, RANDOM_SEED, URL_FEATURE_SCHEMA_PATH
    from training._data import load_labeled
    from src.url.features import extract_url_features
    from src.url.model import URLModel

    df, _ = load_labeled(DEMO_DATA_DIR / "url_demo.csv", "url")
    if URL_FEATURE_SCHEMA_PATH.exists():
        features = list(json.loads(URL_FEATURE_SCHEMA_PATH.read_text(encoding="utf-8"))["features"])
    else:
        features = list(extract_url_features("http://example.com").keys())
    X = pd.DataFrame([extract_url_features(u) for u in df.url])[features]
    y = df.label.astype(int)
    xt, _, yt, _ = train_test_split(X, y, test_size=0.25, stratify=y, random_state=RANDOM_SEED)
    clf = RandomForestClassifier(
        n_estimators=300, max_depth=12, class_weight="balanced", random_state=RANDOM_SEED, n_jobs=1
    )
    clf.fit(xt, yt)
    wrapper = URLModel.__new__(URLModel)
    wrapper.model = clf
    wrapper.features = features
    return wrapper


def _rebuild_text_model_in_memory():
    from sklearn.model_selection import train_test_split
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.svm import LinearSVC
    from sklearn.calibration import CalibratedClassifierCV
    from config.settings import DEMO_DATA_DIR, RANDOM_SEED
    from training._data import load_labeled
    from src.text.model import TextModel

    df, _ = load_labeled(DEMO_DATA_DIR / "text_demo.csv", "text")
    xtr, _, ytr, _ = train_test_split(df.text, df.label, test_size=0.25, stratify=df.label, random_state=RANDOM_SEED)
    vec = TfidfVectorizer(lowercase=True, ngram_range=(1, 2), min_df=1, sublinear_tf=True, max_features=20000)
    a = vec.fit_transform(xtr)
    base = LinearSVC(class_weight="balanced", random_state=RANDOM_SEED)
    clf = CalibratedClassifierCV(base, cv=max(2, min(3, int(ytr.value_counts().min()))), method="sigmoid")
    clf.fit(a, ytr)
    wrapper = TextModel.__new__(TextModel)
    wrapper.vec = vec
    wrapper.model = clf
    return wrapper


@st.cache_resource
def engine():
    eng = CYGUARDEngine()
    url_ok = False
    if eng.url_model is not None:
        try:
            eng.url_model.predict("https://example.com/help")
            url_ok = True
        except Exception as e:
            log.warning("URL model smoke check failed (%s); rebuilding in memory", type(e).__name__)
    if not url_ok:
        try:
            eng.url_model = _rebuild_url_model_in_memory()
            log.info("URL model rebuilt in memory for current runtime")
        except Exception as e:
            log.warning("URL model in-memory rebuild failed: %s", type(e).__name__)

    text_ok = False
    if eng.text_model is not None:
        try:
            eng.text_model.predict("hello")
            text_ok = True
        except Exception as e:
            log.warning("Text model smoke check failed (%s); rebuilding in memory", type(e).__name__)
    if not text_ok:
        try:
            eng.text_model = _rebuild_text_model_in_memory()
            log.info("Text model rebuilt in memory for current runtime")
        except Exception as e:
            log.warning("Text model in-memory rebuild failed: %s", type(e).__name__)
    return eng


# (poster key, tag, title, mode, text or url)
EXAMPLES = [
    ("Message", "Bank alert", "Message",
     "URGENT: Your SBI account has been suspended. Verify immediately within 24 hours or lose access: https://sbi-secure-account-login.xyz"),
    ("Message", "Parcel waiting", "Message",
     "Your parcel could not be delivered. Pay the Rs 49 redelivery fee within 12 hours: http://india-post-redelivery.top/pay"),
    ("Message", "Meeting reminder", "Message", "Hi team, the meeting is moved to 3 pm tomorrow. See you then."),
    ("Link", "Wallet login", "Link", "http://paypa1-secure-login.xyz/verify"),
]


def queue_check(mode: str, value: str) -> None:
    """Ask the Check page to fill itself in and run as soon as it opens."""
    st.session_state["pending"] = {"mode": mode, "value": value}
    st.session_state.pop("result", None)
    st.session_state.pop("error", None)


def looks_like_link(value: str) -> bool:
    v = value.strip()
    return bool(v) and " " not in v and "\n" not in v and ("." in v or v.lower().startswith(("http://", "https://")))
