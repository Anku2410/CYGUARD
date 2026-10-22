# Evaluation Plan

The bundled demo data is for pipeline verification, not a scientific benchmark.

For the final report use an independent dataset and report:

1. accuracy
2. precision
3. recall
4. F1
5. ROC-AUC
6. confusion matrix
7. per-class support
8. latency
9. failure/unavailable-data rate

## Required ablations

A. Text ML only
B. URL ML only
C. Text + URL
D. Text + URL + cognitive
E. Text + URL + cognitive + brand/domain consistency
F. Full CAIS + domain/obfuscation fusion

## Evasion suite

- zero-width insertion
- homoglyph substitution
- mixed-script text
- URL percent encoding
- QR-wrapped URL
- AI-polished social engineering
- brand/domain mismatch
- new-domain examples

The central research question is whether cross-artifact fusion improves detection and explanation compared with isolated classifiers.
