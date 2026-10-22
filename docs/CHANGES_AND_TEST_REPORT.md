# CYGUARD – Test Report & Change Log

Suite: `tests/test_full_suite.py` (257 test items covering all 260 plan sections) + the 8 original tests.
Run: `python -m pytest tests -q`  (fully offline: RDAP is skipped or mocked).

| | Original code | Rebuilt code |
|---|---|---|
| Plan suite (257 items) | **198 pass / 59 fail** | **257 pass / 0 fail** |
| Original tests (8) | 8 pass | 8 pass |

## What failed originally (and the fix, file by file)
| # | Failure on original code | Fix | File |
|---|---|---|---|
| 1 | Whitespace-only text/URL accepted as content | Trimmed; blank -> `InvalidInputError` (HTTP 400) | `src/pipeline/engine.py` |
| 2 | Malformed/non-web URLs (`https://`, `javascript:`, `file:`, `data:`, `mailto:`, `[abc]`, port 99999, `chrome://`) crashed or were analysed as `http://mailto:...` | New `validate_url()`; only http/https/ftp accepted, rest -> clean 400; ftp scored with a warning | `src/url/features.py` |
| 3 | `extract_url_features` could raise on bad IPv6/port | Wrapped, never raises | `src/url/features.py` |
| 4 | Percent-encoded tokens (`%6cogin`) hid suspicious words | Tokens counted on decoded URL | `src/url/features.py` |
| 5 | URL extraction kept trailing `. , ) ] } ; ! ?`; matched `mail.example.com` inside e-mails and `report.pdf` | Better regex + trailing-punctuation strip + file-extension exclusion | `src/preprocessing/normalizer.py` |
| 6 | Only first URL analysed; embedded URL not reflected in `source_type`; explicit URL/`source_type` logic inconsistent | All URLs (max 5) scored, riskiest reported, explicit URL field still primary; `all_urls`, `per_url_risk`, `analyzed_url` returned; source type inferred from effective content, channels EMAIL/SMS/BROWSER/SIMULATOR kept | `src/pipeline/engine.py` |
| 7 | Mixed-script/homoglyph evidence destroyed before measurement | Scripts measured before folding confusables | `normalizer.py` |
| 8 | Zero-width in URL field ignored | Text+URL obfuscation merged | `engine.py` |
| 9 | Brand substring false positives (`amazonian`, `pineapple`, `asbi`, `outlook for the economy`) | Word-boundary match; ambiguous aliases (apple/windows/outlook/chase) need account/security context (`config/brands.json`) | `src/correlation/brand.py`, `config/brands.json` |
| 10 | Brand mentioned but no URL returned empty brand list | Brand reported, mismatch 0 | `brand.py` |
| 11 | Brand only in URL host: silently ignored | Per spec still not scored, but reported as `url_brand_hints` + warning | `brand.py`, `engine.py` |
| 12 | `verified`/`verification` missed (substring/exact terms) | Stem, word-start matching | `src/text/cognitive.py` |
| 13 | Heuristic fallback flagged any text containing "account"/"password" | Fallback now driven by cognitive score | `src/text/model.py` |
| 14 | Corrupt `.joblib` / wrong feature schema crashed start-up or every request | Any load/predict error -> deterministic fallback + warning; schema validated vs extractor | `text/model.py`, `url/model.py`, `engine.py` |
| 15 | Zero/negative/missing fusion weights, missing config -> raw crash | `ConfigurationError`, weights validated; all-zero -> CAIS only; `fuse(None,None,None)=0` | `config/settings.py`, `risk/fusion.py`, `correlation/cais.py` |
| 16 | RDAP: negative age treated as "brand-new" (risk 1.0); malformed JSON/entities/naive dates; failures cached 24 h; IP/localhost queried | Negative -> unknown; hardened parsing; failures cached 5 min; IP/single-label skipped | `src/domain/rdap.py` |
| 17 | Obfuscation score 0 diluted every genuine attack (strong SBI attack only 54.9 = SUSPICIOUS) | Absence of obfuscation no longer counts as evidence of safety | `engine.py` |
| 18 | E-mail: HTML-only mail gave empty body; attachments/encodings fragile | HTML->text (hidden `href`s surfaced), attachments skipped, safe on junk | `src/preprocessing/email_parser.py` |
| 19 | QR: rotation/blur/low-contrast/multi-code failures | Multi-strategy decoder (multi-detect, Aruco detector, contrast stretch, Otsu/CLAHE, 4 rotations, upscale), pixel limit; all payloads analysed | `src/qr/qr_decoder.py` |
| 20 | SHAP URL used wrong column order | Uses model schema order | `shap_attribution.py` |
| 21 | Training accepted bad data; duplicates leaked into test set | Validation (columns, numeric labels, 2 classes, >=4/class, blanks, conflicts), de-duplication, metrics with `zero_division=0`; reports `duplicates_removed` | `training/_data.py`, `train_text.py`, `train_url.py` |
| 22 | `python training/train_all.py` (the Dockerfile step) failed: `No module named training` -> **Docker build broken** | sys.path bootstrap + `PYTHONPATH` | `training/*.py`, `Dockerfile` |
| 23 | Simulator: `No module named src`; no-arg run traceback | Path bootstrap, argparse error, `--offline` | `simulator/simulate.py` |
| 24 | Extension: no try/catch, non-http pages, no host permission | try/catch ("CYGUARD API unavailable"), http/https only, badge fallback, `host_permissions` | `extension/*` |
| 25 | Streamlit crashed (`None*100`) for URL-only input; generic error text | `pct()` helper; only `CYGUARDError` shown, others logged | `app.py` |
| 26 | API: unexpected exceptions leaked | Generic 500, logged without content | `api/main.py` |
| 27 | Env `CYGUARD_API_PORT=abc` crashed import | Safe int parse | `config/settings.py` |
| 28 | Invalid input rejections not logged | Logged (no user content) | `engine.py` |

New: `training/generate_demo_data.py` (+ `data/demo/*_seed.csv`), `.dockerignore`, `docs/CHANGES_AND_TEST_REPORT.md`.
Docker: `CYGUARD_SERVICE=api|ui` selects FastAPI or Streamlit; non-root user; healthcheck.

## Honest caveats
* **Docker was not built here** (no Docker daemon in the sandbox). I verified the exact build command (`python training/train_all.py` without PYTHONPATH) runs, and checked the Dockerfile statically.
* The original demo CSVs contained only ~35 unique text and ~20 unique URL rows (the rest duplicates), so their 1.0 scores were leakage. Models are now trained on ~760/1000 **synthetic** rows; the still-perfect metrics reflect easy synthetic data, **not real-world accuracy**. Use a real labelled corpus for any real claim.
* Behaviour changes versus your plan's "expected": (a) multiple URLs: riskiest analysed instead of first only; (b) negative RDAP age -> unknown instead of 1.0; (c) QR/extension/email improvements. URL-only brand detection stays unscored, as your T248/T249 specify.
* Not testable offline: live RDAP (mocked), real browser extension UI (JS syntax + logic checked, not run in Chrome), Streamlit file-upload widget (text/URL paths run headless).
* Known remaining limits: homoglyph table only covers mapped characters; mixed-script flag also fires on legitimate Hindi+English text (adds a modest obfuscation score); brand list is the 11 configured brands.
