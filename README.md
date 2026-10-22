# CYGUARD — Hybrid Cyberattack Detection & Investigation

## What this rebuild contains

This repository is a functional end-to-end academic prototype for **hybrid cyberattack detection across message/email/SMS text, URLs and QR payloads**.

Implemented components:

1. Automatic input/source handling for text, email, SMS, direct URL and QR.
2. Email `.eml` parsing.
3. Unicode normalization, zero-width removal, homoglyph normalization and mixed-script detection.
4. URL extraction from free text.
5. QR decoding with OpenCV.
6. Cognitive/social-engineering analysis: urgency, fear, authority, action pressure, isolation, reward and formatting pressure.
7. Text ML: TF-IDF + Linear SVM + probability calibration.
8. URL ML: structural features + Random Forest.
9. Shannon entropy and URL structural analysis.
10. Domain intelligence through RDAP with timeout/cache and graceful unavailability.
11. Configurable brand/domain consistency checks.
12. Cross-Artifact Inconsistency Score (CAIS).
13. Neuro-symbolic risk fusion with configurable missing-signal redistribution.
14. Threat/evidence graph.
15. SHAP explanations for trained text and URL models, with safe fallback.
16. Explainable evidence statements.
17. Streamlit investigator dashboard.
18. FastAPI `/health` and `/analyze`.
19. Browser extension that calls the local defensive API for the active page.
20. CLI simulator.
21. Unit and integration tests.
22. Reproducible training scripts and held-out evaluation metrics.
23. Docker deployment.
24. Demo datasets so the repository runs immediately.

## Important research honesty

The bundled `data/demo/*.csv` files are **small seed/demo datasets created to make the repository runnable**. Their 100% held-out scores are not evidence of real-world performance. Real evaluation must use independent, representative, non-leaky public/organizational datasets. The code accepts replacement datasets through the training scripts.

The system never treats an unavailable RDAP result as proof of safety or maliciousness.

## Architecture

INPUT -> NORMALIZE/DE-OBFUSCATE -> TEXT/COGNITIVE + URL/DOMAIN + QR -> CAIS -> FUSION -> EXPLANATION/SHAP/GRAPH -> UI/API

### Neuro-symbolic meaning

- Neural/statistical side: TF-IDF/SVM text probability and Random Forest URL probability.
- Symbolic side: de-obfuscation evidence, cognitive cues, brand-domain consistency, domain age and explicit fusion rules.
- Fusion creates one calibrated 0–100 investigator risk score while retaining component evidence.

## Risk formula

CAIS:

`0.30*URL + 0.20*TEXT + 0.20*MISMATCH + 0.15*COGNITIVE + 0.15*(COGNITIVE*URL)`

Final fusion:

`0.70*CAIS + 0.15*DOMAIN_AGE + 0.15*OBFUSCATION`

If domain-age information is unavailable, its weight is redistributed across available signals. The same principle applies to any unavailable fusion signal.

Threat levels:
- 0–29 SAFE
- 30–59 SUSPICIOUS
- 60–100 CRITICAL

## Setup

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt

python training/train_all.py
pytest -q
```

## Run dashboard

```bash
streamlit run app.py
```

The website has five pages: Home, Check, How it works, Safety tips and About.

- `app.py` — page setup, top menu and navigation
- `views/` — one file per page (`home.py`, `check.py`, `how_it_works.py`, `safety_tips.py`, `about.py`)
- `ui/components.py`, `ui/theme.css`, `ui/shared.py` — rendering helpers, dark theme and shared state
- `.streamlit/config.toml` — theme and static file serving

Fonts (Schibsted Grotesk and JetBrains Mono, SIL OFL) are bundled in `static/fonts/`, so it works offline. Technical detail (signal lanes, SHAP, evidence graph, raw JSON) sits in a collapsed section on the Check page.

## Run API

```bash
uvicorn api.main:app --reload
```

Then POST JSON to `/analyze`, for example:

```json
{
  "text": "URGENT: your account has been suspended. Verify immediately.",
  "url": "https://example.com/login",
  "source_type": "MESSAGE_URL"
}
```

For deterministic offline demos, add:

```json
"metadata": {"skip_domain_intelligence": true}
```

## Run simulator

```bash
python simulator/simulate.py --all
```

## Train on your own data

Text CSV must contain:
- `text`
- `label` (0 benign, 1 malicious/phishing)

URL CSV must contain:
- `url`
- `label` (0 benign, 1 malicious/phishing)

Then call:

```bash
python training/train_text.py
python training/train_url.py
```

The scripts write models, feature schema and JSON metrics under `models/`.

## Evaluation / ablation

The repository keeps text and URL evaluation separate so that a report can compare:
- text-only ML
- URL-only ML
- cognitive/rule signals
- full hybrid CAIS/fusion

A real dissertation/major-project evaluation should additionally run:
- confusion matrices
- precision/recall/F1/ROC-AUC
- adversarial Unicode tests
- QR tests
- brand/domain mismatch tests
- newly registered-domain tests
- AI-polished phishing tests
- an ablation study
- an external hold-out set

## Security boundaries

This is a **defensive analysis tool**. It does not visit or execute a submitted destination. RDAP is the only optional external network operation, and it is bounded by a timeout. QR decoding is performed locally. The browser extension only sends the current URL to the configured local API.

## Known operational constraints

No software can honestly guarantee zero false positives/negatives. Domain registration data can be unavailable or delayed. A new legitimate domain can look suspicious. A sophisticated phishing site can use a long-established compromised domain. Therefore the final score is evidence aggregation, not a verdict of legal certainty.

## File map

- `src/pipeline/engine.py` — orchestration
- `src/preprocessing/normalizer.py` — de-obfuscation and URL extraction
- `src/preprocessing/email_parser.py` — `.eml` parsing
- `src/qr/qr_decoder.py` — QR decoding
- `src/text/cognitive.py` — social-engineering/cognitive features
- `src/text/model.py` — text inference
- `src/url/features.py` — URL features and entropy
- `src/url/model.py` — URL inference
- `src/domain/rdap.py` — domain age intelligence
- `src/correlation/brand.py` — brand/domain consistency
- `src/correlation/cais.py` — CAIS
- `src/correlation/graph.py` — evidence graph
- `src/risk/fusion.py` — final risk
- `src/explainability/shap_attribution.py` — SHAP
- `app.py` — Streamlit dashboard
- `views/`, `ui/` — website pages, components and theme
- `api/main.py` — FastAPI
- `training/` — reproducible model training
- `tests/` — automated verification
