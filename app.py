import streamlit as st
from ui import components as ui

st.set_page_config(page_title="CYGUARD — is this a scam?", page_icon="🧬", layout="wide")
ui.inject_theme()

home = st.Page("views/home.py", title="Home", default=True)
check = st.Page("views/check.py", title="Check", url_path="check")
how = st.Page("views/how_it_works.py", title="How it works", url_path="how-it-works")
tips = st.Page("views/safety_tips.py", title="Safety tips", url_path="safety-tips")
about = st.Page("views/about.py", title="About", url_path="about")

page = st.navigation([home, check, how, tips, about], position="hidden")

with st.container(key="nav"):
    cols = st.columns([4, 1, 1, 1.5, 1, 1, 1.4], vertical_alignment="center")
    cols[0].markdown(ui.brand_html(), unsafe_allow_html=True)
    for col, p in zip(cols[1:5], [home, check, how, tips]):
        col.page_link(p, label=p.title)
    cols[5].page_link(about, label="About")
    with cols[6].container(key="nav-cta"):
        st.page_link(check, label="Check now")

page.run()
ui.footer()
