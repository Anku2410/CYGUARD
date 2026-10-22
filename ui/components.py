"""Presentation helpers for the CYGUARD website.

Everything here only *renders* data the engine already produced. All dynamic text is
HTML-escaped (`esc`) because it may contain attacker-controlled content.
"""
from __future__ import annotations

import html
from pathlib import Path

import streamlit as st

from config.settings import RISK_THRESHOLDS

_CSS_PATH = Path(__file__).with_name("theme.css")

# level -> (css class, headline, plain-language meaning, what to do next)
LEVELS = {
    "SAFE": ("safe", "Looks safe", "We found no strong warning signs. Still, be careful with anything that asks for money or codes.",
             ["No action needed.", "If it asks for money, a code or a password you didn't expect, check with the sender another way first."]),
    "SUSPICIOUS": ("warn", "Be careful", "Some things about this look off. Don't act on it until you've checked it another way.",
                   ["Don't click links or open attachments yet.", "Contact the company using the number or app you already trust, not the one in this message.",
                    "Not sure? Ask a friend or family member before you reply."]),
    "CRITICAL": ("crit", "Likely a scam", "This has strong signs of a scam. Don't click, don't reply, and don't share any details.",
                 ["Don't click any link or open any attachment.", "Don't share codes, passwords, card or bank details.",
                  "Contact the company using the number on its official website.", "Delete it, and report it as spam or phishing."]),
}
BAND = {"safe": "var(--band-safe)", "warn": "var(--band-warn)", "crit": "var(--band-crit)"}
COMPONENT_NAMES = {
    "url_risk": "URL risk", "text_risk": "Message text risk", "mismatch": "Brand–domain mismatch",
    "cognitive_impact": "Pressure tactics", "interaction_factor": "Pressure × URL",
    "cais": "Cross-artifact score", "domain_age_risk": "Domain age", "obfuscation_risk": "Obfuscation",
}
FEATURE_NAMES = {
    "url_length": "URL length", "host_length": "Host length", "path_length": "Path length",
    "subdomain_count": "Subdomains", "dot_count": "Dots", "hyphen_count": "Hyphens",
    "digit_ratio": "Digit ratio", "special_ratio": "Special-character ratio", "entropy": "Entropy",
    "is_https": "Uses HTTPS", "is_ip": "IP address host", "suspicious_token_count": "Suspicious words",
    "query_count": "Query parameters", "fragment_present": "Has fragment", "punycode": "Punycode",
    "tld_length": "TLD length", "has_at": "Contains @", "double_slash_path": "Double slash in path",
}
MODEL_LABEL = {"url": "URL", "text": "Text"}
FLAG_FEATURES = {"is_https", "is_ip", "fragment_present", "punycode", "has_at", "double_slash_path"}
_REASON_TEXT = {
    "Urgency": "It rushes you to act fast", "Fear": "It tries to scare you", "Authority": "It pretends to be an official sender",
    "Action Pressure": "It pushes you to click, log in or verify", "Isolation": "It tells you not to talk to anyone",
    "Reward": "It promises a prize or reward", "Format Pressure": "It uses shouting or heavy formatting",
}


# ---------------------------------------------------------------- helpers
def esc(value) -> str:
    """Escape for HTML and neutralise characters Streamlit's markdown would act on."""
    s = html.escape("" if value is None else str(value), quote=True)
    return s.replace("$", "&#36;").replace("\n", " ").replace("\r", " ")


def pct(v) -> float:
    return 0.0 if v is None else float(v) * 100


def tone(v: float | None) -> str:
    if v is None:
        return "safe"
    return "safe" if v < 0.3 else "warn" if v < 0.6 else "crit"


def md(markup: str) -> None:
    st.markdown(markup, unsafe_allow_html=True)


def inject_theme() -> None:
    st.markdown(f"<style>{_CSS_PATH.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


def friendly_reason(text: str) -> str:
    """Rewrite the engine's technical evidence lines in everyday words (unknown lines pass through)."""
    for key, plain in _REASON_TEXT.items():
        if text.startswith(f"{key} cues:"):
            return f"{plain} ({text.split(':', 1)[1].strip()})"
    if text.startswith("The URL analysis indicates"):
        return "The link looks like the ones used in scams."
    if text.startswith("A mentioned brand does not match"):
        return "It names a well-known company, but the link goes somewhere else."
    if text.startswith("No strong malicious indicators"):
        return "We didn't find any strong warning signs."
    return text


def friendly_warning(text: str) -> str:
    if text.startswith("Domain intelligence"):
        return "We couldn't look up how old the website is, so that clue was left out. The rest of the checks still count."
    return text


# ---------------------------------------------------------------- site frame
def brand_html() -> str:
    return '<div class="tdna-brand">CYGUARD</div>'


def page_heading(title: str, text: str = "") -> None:
    md(f'<div class="tdna-page-h" role="heading" aria-level="1">{esc(title)}</div>' + (f'<p class="tdna-page-p">{esc(text)}</p>' if text else ""))


def row_heading(title: str, sub: str = "") -> None:
    md(f'<div class="tdna-row-h">{esc(title)}' + (f"<small>{esc(sub)}</small>" if sub else "") + "</div>")


def tiles(items) -> None:
    """Horizontally scrolling row of (title, text) cards."""
    icon = '<svg width="22" height="22" viewBox="0 0 22 22" aria-hidden="true"><rect x="2" y="4" width="12" height="3" rx="1.5" fill="#FF5A67"/><rect x="2" y="9.5" width="18" height="3" rx="1.5" fill="#F5B83D"/><rect x="2" y="15" width="9" height="3" rx="1.5" fill="#46D369"/></svg>'
    md('<div class="tdna-scroll">' + "".join(
        f'<div class="tdna-tile"><div class="ic">{icon}</div><b>{esc(t)}</b><p>{esc(d)}</p></div>' for t, d in items) + "</div>")


def steps(items) -> None:
    md('<div class="tdna-grid3">' + "".join(
        f'<div class="tdna-step"><div class="n">{i}</div><b>{esc(t)}</b><p>{esc(d)}</p></div>' for i, (t, d) in enumerate(items, 1)) + "</div>")


def footer() -> None:
    md('<div class="tdna-foot"><b>CYGUARD</b> is a study project, not a guarantee. It can miss scams and can flag genuine '
       "messages, and its models are trained on a small demo data set. Nothing you submit is opened or run. The only outside "
       "lookup is a domain-age check, and QR pictures are read on this computer.</div>")


def hero_art() -> str:
    bars = [("#46D369", 55), ("#F5B83D", 80), ("#FF5A67", 100), ("#F5B83D", 65), ("#FF5A67", 85)]
    return '<div class="tdna-hero-art" aria-hidden="true">' + "".join(
        f'<i style="--c:{c};width:{w}%"></i>' for c, w in bars) + "</div>"


def poster(tag: str, title: str, snippet: str) -> None:
    md(f'<span class="tdna-poster-tag">{esc(tag)}</span><div class="tdna-poster-t">{esc(title)}</div>'
       f'<p class="tdna-poster-s">{esc(snippet[:90] + ("…" if len(snippet) > 90 else "")).replace("://", ":<wbr>//")}</p>')


# ---------------------------------------------------------------- result
def result(r) -> None:
    score = float(r.risk_score or 0.0)
    level = r.threat_level or "SUSPICIOUS"
    cls, headline, meaning, todo = LEVELS.get(level, LEVELS["SUSPICIOUS"])
    reasons = "".join(f"<li>{esc(friendly_reason(e))}</li>" for e in r.explanations) or "<li>No details were produced.</li>"
    nxt = "".join(f"<li>{esc(t)}</li>" for t in todo)
    dot = {"safe": "var(--safe)", "warn": "var(--warn)", "crit": "var(--crit)"}[cls]
    safe_max, susp_max = RISK_THRESHOLDS["SAFE_MAX"], RISK_THRESHOLDS["SUSPICIOUS_MAX"]
    w1, w2, w3 = safe_max + 1, susp_max - safe_max, 100 - (susp_max + 1)
    pos = max(0.0, min(100.0, score))
    notes = "".join(f'<div class="tdna-note">{esc(friendly_warning(w))}</div>' for w in r.warnings)
    md(
        f'<div class="tdna-res {cls}" role="status"><div class="tdna-res-top"><div>'
        f'<div class="tdna-res-level">{esc(headline)}</div><p class="tdna-res-meaning">{esc(meaning)}</p></div>'
        f'<div class="tdna-res-score"><b>{score:.0f}</b><small>risk out of 100</small></div></div>'
        f'<div class="tdna-scale" role="img" aria-label="Risk {score:.0f} out of 100"><div class="tdna-scale-bar">'
        f'<i style="width:{w1}%"></i><i style="width:{w2}%"></i><i style="width:{w3}%"></i></div>'
        f'<span class="tdna-marker" style="left:{pos}%"></span></div>{notes}</div>'
        f'<div class="tdna-two"><div class="tdna-panel"><h3>Why we say this</h3><ul class="tdna-list" style="--dot:{dot}">{reasons}</ul></div>'
        f'<div class="tdna-panel"><h3>What to do</h3><ul class="tdna-list todo">{nxt}</ul></div></div>'
    )


# ---------------------------------------------------------------- gel profile
def _lane(label: str, value: float | None, note: str = "", na_text: str = "n/a") -> str:
    if value is None:
        return (
            f'<div class="tdna-lane na"><div class="tdna-lane-label">{esc(label)}<small>{esc(note)}</small></div>'
            f'<div class="tdna-track"></div><div class="tdna-lane-val">{esc(na_text)}</div></div>'
        )
    v = max(0.0, min(1.0, value)) * 100
    return (
        f'<div class="tdna-lane" role="img" aria-label="{esc(label)} {v:.0f} percent">'
        f'<div class="tdna-lane-label">{esc(label)}<small>{esc(note)}</small></div>'
        f'<div class="tdna-track" style="--b:{BAND[tone(value)]}"><span class="tdna-trail" style="width:{v:.1f}%"></span>'
        f'<span class="tdna-slab" style="left:{v:.1f}%"></span></div>'
        f'<div class="tdna-lane-val">{v:.0f}%</div></div>'
    )


def _gel(lanes: list[str], title: str, hint: str, ghost: bool = False) -> str:
    axis = (
        '<div class="tdna-gel-axis"><div></div><div><span>Low risk</span><span>High risk</span></div><div></div></div>'
    )
    return (
        f'<div class="tdna-gel{" ghost" if ghost else ""}"><div class="tdna-gel-head"><b>{esc(title)}</b>'
        f"<span>{esc(hint)}</span></div>{''.join(lanes)}{axis}</div>"
    )


def signal_values(result, age_risk):
    """(label, value 0..1 or None, note) for each lane — same data the old dashboard showed, plus brand mismatch."""
    t = result.text_analysis.get("risk")
    u = result.url_analysis.get("risk")
    c = result.cognitive_analysis.get("score")
    o = result.obfuscation_analysis.get("score")
    b = result.brand_analysis.get("mismatch") if result.brand_analysis.get("detected_brands") else None
    di = result.domain_intelligence or {}
    age_note = (
        f"{di['age_days']} days old" if di.get("available") and di.get("age_days") is not None
        else "Lookup unavailable" if di else "No domain to check"
    )
    return [
        ("Message text", t, "Language model" if t is not None else "No message"),
        ("URL", u, "Link structure model" if u is not None else "No link found"),
        ("Pressure tactics", c, "Urgency, fear, authority" if c is not None else "No message"),
        ("Brand mismatch", b, "Named brand vs. link domain" if b is not None else "No brand named"),
        ("Obfuscation", o, "Hidden or look-alike characters"),
        ("Domain age", age_risk, age_note),
    ]


def gel_profile(result, age_risk) -> None:
    lanes = [_lane(l, v, n) for l, v, n in signal_values(result, age_risk)]
    md(_gel(lanes, "Threat profile", "Each lane is one signal. The further right the band, the riskier it is."))


# ---------------------------------------------------------------- detail blocks
def _bar(label: str, value: float | None, color: str | None = None, text: str | None = None) -> str:
    if value is None:
        return (f'<div class="tdna-bar na"><span>{esc(label)}</span><span class="t"></span>'
                f'<span class="v">{esc(text or "n/a")}</span></div>')
    v = max(0.0, min(1.0, value)) * 100
    c = color or {"safe": "var(--safe)", "warn": "var(--warn)", "crit": "var(--crit)"}[tone(value)]
    return (f'<div class="tdna-bar"><span>{esc(label)}</span><span class="t"><i style="width:{v:.1f}%;--c:{c}"></i></span>'
            f'<span class="v">{esc(text or f"{v:.0f}%")}</span></div>')


def _chips(items, kind: str = "") -> str:
    if not items:
        return '<p class="tdna-empty-line">None found</p>'
    return '<div class="tdna-chips">' + "".join(f'<span class="tdna-chip {kind}">{esc(i)}</span>' for i in items) + "</div>"


def _kv(rows) -> str:
    return '<dl class="tdna-kv">' + "".join(f"<dt>{esc(k)}</dt><dd>{v}</dd>" for k, v in rows) + "</dl>"


def _box(title: str, body: str) -> str:
    return f'<div class="tdna-box"><h4>{esc(title)}</h4>{body}</div>'


def score_build(result) -> None:
    comps = result.cais.get("components") or {}
    weights = result.cais.get("weight_redistribution") or {}
    rows = "".join(
        _bar(f"{COMPONENT_NAMES.get(k, k)} ({weights.get(k, 0) * 100:.0f}%)", v, text=f"{float(v) * 100:.0f}%")
        for k, v in comps.items() if v is not None
    )
    contrib = result.risk_contributions or {}
    crow = "".join(
        _kv([(COMPONENT_NAMES.get(k, k), f"{float(v):.1f} points")]) for k, v in contrib.items()
    )
    md('<div class="tdna-grid">' + _box("Cross-artifact score (CAIS), with weights", rows or '<p class="tdna-empty-line">No components</p>') +
       _box("Final score contributions", (crow or '<p class="tdna-empty-line">None</p>') +
            '<p class="tdna-empty-line" style="margin-top:.6rem">Signals that could not be measured are left out and the remaining weights are rescaled.</p>') + "</div>")


def pressure_block(result) -> None:
    cog = result.cognitive_analysis or {}
    sig = cog.get("signals") or {}
    matched = cog.get("matched_terms") or {}
    if not sig:
        md(_box("Pressure tactics", '<p class="tdna-empty-line">No message text was analysed.</p>'))
        return
    bars = "".join(_bar(k.replace("_", " ").capitalize(), v) for k, v in sig.items())
    terms = "".join(
        f'<div style="margin-top:.5rem"><div class="tdna-sub" style="margin:0 0 .2rem">{esc(k.replace("_", " ").capitalize())}</div>{_chips(v, "bad")}</div>'
        for k, v in matched.items() if v
    )
    md('<div class="tdna-grid">' + _box("Pressure tactics", bars) + _box("Trigger words found", terms or '<p class="tdna-empty-line">None found</p>') + "</div>")


def url_block(result) -> None:
    ua = result.url_analysis or {}
    if not ua:
        md(_box("URL", '<p class="tdna-empty-line">No URL was found in the input.</p>'))
        return
    per = ua.get("per_url_risk") or {}
    urls = "".join(
        f'<span class="tdna-url">{esc(u)}</span>' + _bar("Risk", r) for u, r in per.items()
    ) or f'<span class="tdna-url">{esc(ua.get("analyzed_url", ""))}</span>'
    feats = ua.get("features") or {}
    rows = []
    for k, v in feats.items():
        if k in FLAG_FEATURES:
            good = bool(v) if k == "is_https" else not v   # HTTPS present is good; the other flags are warnings
            val = f'<span class="tdna-chip {"ok" if good else "bad"}">{"Yes" if v else "No"}</span>'
        else:
            val = f"{v:.3f}".rstrip("0").rstrip(".") if isinstance(v, float) else esc(v)
        rows.append((FEATURE_NAMES.get(k, k), val))
    md('<div class="tdna-grid">' + _box("Analysed links", urls) + _box("Link features", _kv(rows) if rows else "") + "</div>")


def domain_block(result) -> None:
    di = result.domain_intelligence or {}
    br = result.brand_analysis or {}
    ob = result.obfuscation_analysis or {}
    if di.get("available"):
        age = di.get("age_days")
        rows = [("Domain", f'<span class="tdna-mono">{esc(di.get("domain"))}</span>'),
                ("Registered", esc(di.get("registered_at") or "Unknown")),
                ("Age", esc(f"{age} days") if age is not None else "Unknown"),
                ("Registrar", esc(di.get("registrar") or "Unknown"))]
        dom = _kv(rows)
    elif di:
        dom = _kv([("Domain", f'<span class="tdna-mono">{esc(di.get("domain"))}</span>'), ("Status", "Lookup unavailable")]) + \
            '<p class="tdna-empty-line" style="margin-top:.6rem">An unavailable lookup is not treated as safe or unsafe. Domain age is left out of the score.</p>'
    else:
        dom = '<p class="tdna-empty-line">No domain to check.</p>'
    brands = br.get("detected_brands") or []
    det = "".join(
        f'<div style="margin-top:.4rem">{esc(d.get("brand"))} → <span class="tdna-mono">{esc(d.get("domain"))}</span> '
        f'{_chips(["Legitimate" if d.get("legitimate") else "Does not match"], "ok" if d.get("legitimate") else "bad")}</div>'
        for d in br.get("details") or []
    )
    brand = _chips(brands) + det if brands else '<p class="tdna-empty-line">No known brand named in the message.</p>'
    obf = _kv([
        ("Hidden characters", esc(ob.get("zero_width_count", 0))),
        ("Look-alike letters", esc(ob.get("homoglyph_count", 0))),
        ("Mixed scripts", "Yes" if ob.get("mixed_script") else "No"),
    ])
    md('<div class="tdna-grid">' + _box("Domain registration", dom) + _box("Brand and domain match", brand) +
       _box("Hidden characters", obf) + "</div>")
    norm = ob.get("normalized")
    if norm:
        md('<div class="tdna-sect">Text after cleanup<small>Zero-width and look-alike characters normalised</small></div>')
        st.code(norm, language=None, wrap_lines=True)
    qr = result.qr_analysis or {}
    if qr:
        md('<div class="tdna-sect">QR code</div>')
        st.json(qr, expanded=False)


def attribution_block(result) -> None:
    import plotly.graph_objects as go

    ma = result.model_attribution or {}
    if not ma:
        md('<p class="tdna-empty-line">No model attribution is available for this input.</p>')
        return
    md('<p class="tdna-sub">How much each feature pushed the model toward “malicious” (right) or “benign” (left).</p>')
    cols = st.columns(len(ma))
    for col, (name, data) in zip(cols, ma.items()):
        feats = [f for f in (data.get("features") or []) if abs(f.get("contribution", 0)) > 1e-9]
        feats = sorted(feats, key=lambda f: abs(f["contribution"]), reverse=True)[:8][::-1]
        with col:
            md(f'<div class="tdna-sect" style="margin-top:.4rem">{esc(MODEL_LABEL.get(name, name.capitalize()))} model<small>{esc(data.get("method", ""))}</small></div>')
            if not feats:
                md('<p class="tdna-empty-line">No single feature moved the model output for this input.</p>')
                continue
            labels = [FEATURE_NAMES.get(f["feature"], f["feature"]) for f in feats]
            vals = [f["contribution"] for f in feats]
            fig = go.Figure(go.Bar(
                x=vals, y=labels, orientation="h",
                marker_color=["#FF5A67" if v > 0 else "#46D369" for v in vals],
                hovertemplate="%{y}: %{x:+.3f}<extra></extra>",
            ))
            fig.update_layout(
                height=max(200, 36 * len(feats) + 60), margin=dict(l=0, r=10, t=6, b=30),
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", showlegend=False,
                font=dict(family="Schibsted Grotesk, system-ui, sans-serif", size=13, color="#F4F4F4"),
                xaxis=dict(zeroline=True, zerolinecolor="#F4F4F4", gridcolor="#D3DCE5", title="Push toward malicious"),
                yaxis=dict(automargin=True),
            )
            try:
                st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
            except TypeError:
                st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


_NODE_STYLE = {
    "MESSAGE": ("#DCE4FF", "#4C63D8"), "COGNITIVE": ("#FBEBC8", "#A8690A"), "URL": ("#FFD9DD", "#C2263F"),
    "DOMAIN": ("#FFD9DD", "#C2263F"), "BRAND": ("#D6F5DF", "#12805C"), "QR": ("#DCE4FF", "#4C63D8"),
}


def graph_block(result) -> None:
    g = result.threat_graph or {}
    nodes, edges = g.get("nodes") or [], g.get("edges") or []
    if not nodes:
        md('<p class="tdna-empty-line">No evidence graph for this input.</p>')
        return

    def q(s) -> str:
        return str(s).replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ")[:80]

    dot = ['digraph G{rankdir=LR;bgcolor="transparent";nodesep=.5;ranksep=.6;'
           'node[shape=box,style="rounded,filled",fontname="Helvetica",fontsize=16,margin="0.25,0.14",penwidth=1.4];'
           'edge[color="#9a9a9a",arrowsize=.7];']
    for n in nodes:
        fill, line = _NODE_STYLE.get(n.get("type"), ("#EDF1F5", "#5A6B7B"))
        score = n.get("score")
        label = q(n.get("label", n.get("id"))) + (f"\\n{float(score) * 100:.0f}%" if score is not None else "")
        dot.append(f'"{q(n["id"])}"[label="{label}",fillcolor="{fill}",color="{line}"];')
    for e in edges:
        dot.append(f'"{q(e["source"])}"->"{q(e["target"])}";')
    dot.append("}")
    md('<p class="tdna-sub">How the message, link, domain and any named brand connect to each other.</p>')
    try:
        st.graphviz_chart("".join(dot), width="stretch")
    except TypeError:  # older Streamlit
        st.graphviz_chart("".join(dot), use_container_width=True)
