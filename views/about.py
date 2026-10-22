import streamlit as st
from ui import components as ui

ui.page_heading("About CYGUARD", "A study project that explains why a message or link looks like a scam.")
ui.md('<div class="tdna-grid3">'
      '<div class="tdna-panel"><h3>What it is</h3><p class="tdna-sub">A tool that checks messages, emails, links and QR codes for phishing and social-engineering tricks, and explains the result in plain words.</p></div>'
      '<div class="tdna-panel"><h3>What it isn’t</h3><p class="tdna-sub">A guarantee. Its models learn from a small demo data set, so a result is a second opinion and not proof either way.</p></div>'
      '<div class="tdna-panel"><h3>Your privacy</h3><p class="tdna-sub">Nothing you submit is opened or run. The only outside lookup is a domain-age check, and QR pictures are read locally.</p></div></div>')
ui.row_heading("For developers")
st.markdown("The same engine is available as a local API and a browser extension. See the README for setup.")
