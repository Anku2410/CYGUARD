# CYGUARD Architecture

## Processing contract

Every request becomes `AnalysisInput`. The engine then creates a normalized internal evidence set without discarding the original payload.

### 1. Ingestion
Text, `.eml`, URL, QR.

### 2. De-obfuscation
NFKC normalization, zero-width detection/removal, common homoglyph normalization, mixed-script detection, percent decoding and URL extraction.

### 3. Artifact analysis
Text ML and cognitive intent operate on normalized text. URL ML and structural features operate on the extracted destination. QR is decoded locally before routing its payload.

### 4. External intelligence
RDAP is optional and bounded. Unavailable data remains unavailable.

### 5. Cross-artifact reasoning
Brand mentions are compared against configured legitimate domains. Cognitive pressure interacts with URL risk in CAIS.

### 6. Fusion
Configurable CAIS and final fusion produce a 0–100 score.

### 7. Explainability
Evidence statements, SHAP model attribution and a graph of message/brand/URL/domain/evasion relationships are returned.

## Why this is neuro-symbolic

Statistical classifiers provide probabilistic evidence. Explicit rules provide interpretable security constraints and relationships. Neither is presented as sufficient alone.

## Why the project can resist common evasion

The system normalizes before classification, while retaining a separate obfuscation report. This allows a hidden character or look-alike character to be both neutralized for downstream analysis and reported as evidence.
