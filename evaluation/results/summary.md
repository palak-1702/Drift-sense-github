# Evaluation Summary

Ran **30** randomized (reference, search) test cases through
`localization.localize.localize()`, using DRAM-style and FinFET-style
layouts in roughly equal proportion, including a few deliberately harder
edge cases (near-border crops, extra-noisy search images).

**Tolerance definition:** a prediction counts as correct if it lands within
**15 pixels** (search-image pixel grid, 1 px = 10 nm at the
stated 10x scale) of the true downsampled ground-truth center.

| Metric | Value |
| --- | --- |
| Test cases | 30 |
| % within tolerance | **96.7%** |
| Mean error (px) | 9.17 |
| Median error (px) | 0.41 |
| Max error (px) | 261.61 |
| Mean runtime / pair (s) | 0.2074 |
| Median runtime / pair (s) | 0.2043 |
| Max runtime / pair (s) | 0.273 |
| Reported single-pair computation time (s) | 0.247 |

Full per-case results: `eval_log.csv`. Honest failure case: `failure_case.md`.
