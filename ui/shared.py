"""State and data shared by every page."""
import streamlit as st
from src.pipeline.engine import CYGUARDEngine


@st.cache_resource
def engine():
    return CYGUARDEngine()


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
