import base64
import streamlit as st
from src.schemas import AnalysisInput, SourceType
from src.exceptions import CYGUARDError
from src.domain.rdap import domain_age_risk
from src.logging_config import get_logger
from ui import components as ui
from ui.shared import engine

log = get_logger("app")
MODES = ["Message", "Link", "QR code"]

ui.page_heading("Check something", "Choose what you want to check, add it below, then press Check now.")

# A card on the home page may have queued something to check.
pending = st.session_state.pop("pending", None)
if pending:
    st.session_state["mode"] = pending["mode"]
    st.session_state["msg_text" if pending["mode"] == "Message" else "url_text"] = pending["value"]
st.session_state.setdefault("mode", "Message")

text = url = qr = None
source = SourceType.TEXT
with st.container(key="checkbox"):
    mode = st.radio("What are you checking?", MODES, horizontal=True, key="mode", label_visibility="collapsed")
    if mode == "Message":
        text = st.text_area("Paste the message or email", height=170, key="msg_text",
                            placeholder="Paste it exactly as you got it, including any links.")
        with st.expander("Have an email file instead?"):
            ef = st.file_uploader("Upload an .eml file", type=["eml"])
            if ef:
                from src.preprocessing.email_parser import parse_email
                parsed = parse_email(ef.getvalue())
                st.markdown(ui._kv([("From", ui.esc(parsed["from"])), ("To", ui.esc(parsed["to"])),
                                    ("Subject", ui.esc(parsed["subject"]))]), unsafe_allow_html=True)
                text = (parsed["subject"] + "\n" + parsed["body"]).strip(); source = SourceType.EMAIL
    elif mode == "Link":
        url = st.text_input("Paste the link", key="url_text", placeholder="https://")
        source = SourceType.URL
    else:
        f = st.file_uploader("Upload a picture of the QR code", type=["png", "jpg", "jpeg", "webp"])
        if f:
            qr = base64.b64encode(f.getvalue()).decode(); source = SourceType.QR
    go = st.button("Check now", type="primary")

if go or pending:
    st.session_state.pop("error", None)
    try:
        with st.spinner("Checking…"):
            st.session_state["result"] = engine().analyze(
                AnalysisInput(text=text, url=url, qr_image_base64=qr, source_type=source))
    except CYGUARDError as e:
        st.session_state.pop("result", None)
        msg = str(e)
        st.session_state["error"] = msg + " Add a message, a link or a QR picture first." if "No analyzable" in msg else msg
    except Exception as e:
        log.error("UI error: %s", type(e).__name__)
        st.session_state.pop("result", None)
        st.session_state["error"] = "Something went wrong while checking. Please try again."

if st.session_state.get("error"):
    st.error(st.session_state["error"])

r = st.session_state.get("result")
if r is not None:
    ui.result(r)
    with st.expander("See the technical details"):
        age = domain_age_risk(r.domain_intelligence or {})
        ui.gel_profile(r, age)
        t_link, t_sig, t_attr, t_graph, t_raw = st.tabs(
            ["Links & domain", "Pressure & score", "Model attribution", "Evidence graph", "Raw data"])
        with t_link:
            ui.url_block(r)
            ui.md('<div class="tdna-sect"></div>')
            ui.domain_block(r)
        with t_sig:
            ui.pressure_block(r)
            ui.md('<div class="tdna-sect">How the score is built</div>')
            ui.score_build(r)
        with t_attr:
            ui.attribution_block(r)
        with t_graph:
            ui.graph_block(r)
        with t_raw:
            st.download_button("Download full report (JSON)", r.model_dump_json(indent=2),
                               file_name="CYGUARD-report.json", mime="application/json")
            st.json(r.model_dump(mode="json"), expanded=False)
