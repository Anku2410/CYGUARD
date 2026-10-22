import streamlit as st
from ui import components as ui

ui.page_heading("How it works", "CYGUARD looks for the clues scammers leave behind, then explains what it found.")
ui.steps([
    ("You add it", "A message, an email, a link or a QR picture."),
    ("We look for clues", "Scam wording, fake-looking links, pressure tactics, mismatched company names and hidden characters."),
    ("We give you one answer", "Looks safe, be careful or likely a scam, plus the reasons and what to do next."),
])
ui.row_heading("Common questions")
with st.expander("Do you open the link or run anything?"):
    st.write("No. Nothing you submit is opened or run. The only outside lookup is a domain-age check, and it is skipped when it isn’t available. QR pictures are read on this computer.")
with st.expander("How accurate is it?"):
    st.write("It is a study project trained on a small demo data set, so it can miss scams and it can flag genuine messages. Treat the answer as a helpful second opinion, not proof.")
with st.expander("What does the risk number mean?"):
    st.write("It runs from 0 to 100. Up to 29 is Looks safe, 30 to 59 is Be careful, and 60 or more is Likely a scam.")
with st.expander("What if the domain-age check isn’t available?"):
    st.write("Then that clue is left out and the rest of the evidence is used. A missing lookup is never treated as a sign that something is safe or unsafe.")
c1, c2 = st.columns([3, 1], vertical_alignment="center")
c1.markdown("Ready to try it?")
c2.page_link("views/check.py", label="Check something")
