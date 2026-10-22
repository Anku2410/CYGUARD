import streamlit as st
from ui import components as ui
from ui.shared import EXAMPLES, queue_check, looks_like_link

with st.container(key="hero"):
    ui.md(ui.hero_art() + '<div class="tdna-hero-h" role="heading" aria-level="1">Got a strange message? Find out if it’s a scam.</div>'
          '<p class="tdna-hero-p">Paste a text, email or link. In a few seconds we tell you if it looks safe, and why.</p>')
    value = st.text_area("Paste it here", height=110, key="home_box", label_visibility="collapsed",
                         placeholder="Paste a message or link here…")
    if st.button("Check now", type="primary", key="home_go"):
        if value.strip():
            queue_check("Link" if looks_like_link(value) else "Message", value.strip())
        st.switch_page("views/check.py")

ui.row_heading("Try one of these", "Not sure how it works? Tap a card and see what we say.")
cols = st.columns(len(EXAMPLES), gap="medium")
for i, (col, (tag, title, mode, text)) in enumerate(zip(cols, EXAMPLES)):
    with col.container(key=f"ex{i}"):
        ui.poster(tag, title, text)
        if st.button("Check this", key=f"go_{i}"):
            queue_check(mode, text)
            st.switch_page("views/check.py")

ui.row_heading("What we look at", "Scammers leave clues. We check all of these.")
ui.tiles([
    ("The message", "Words that scammers like to use, such as “urgent”, “verify now” or “you have won”."),
    ("The link", "Whether the web address looks fake, hidden or built to trick you."),
    ("The pressure", "Does it rush you, scare you or tell you to keep it secret?"),
    ("Who it pretends to be", "A bank or shop name that doesn’t match the link it sends you to."),
    ("Hidden tricks", "Look-alike letters and invisible characters used to fool filters."),
    ("QR codes", "We read the link inside a QR picture before you ever scan it."),
])

ui.row_heading("Three easy steps")
ui.steps([
    ("Paste it", "Copy the message or link, or upload a QR picture."),
    ("We check it", "It takes a few seconds and nothing is opened or run."),
    ("You get a clear answer", "Looks safe, be careful or likely a scam, with the reasons and what to do next."),
])

ui.row_heading("Stay one step ahead")
c1, c2 = st.columns([3, 1], vertical_alignment="center")
c1.markdown("Real banks never ask for your PIN, OTP or password by message. Read our short guide to the most common scams.")
c2.page_link("views/safety_tips.py", label="Read the safety tips")
