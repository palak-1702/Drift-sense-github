# Latest Team Benchmark Run

This file records the latest benchmark output supplied by the team on **17 August 2026**. It is kept separately from `summary.md` because runtime is hardware/environment dependent and the repository's committed `eval_log.csv` was generated in an earlier environment.

## Results

- Test cases: **30**
- Tolerance: **15 px** in search-image coordinates
- Success: **96.7% (29/30)**
- Mean error: **9.17 px**
- Median error: **0.41 px**
- Maximum error: **261.61 px**
- Mean localization runtime: **0.1799 s / pair**
- Median localization runtime: **0.1783 s / pair**
- Maximum localization runtime: **0.2855 s / pair**
- First reported single-pair runtime: **0.1911 s**

## Observed miss

- Seed: **5026**
- Style: **DRAM**
- Error: **261.61 px**
- Match score reported: **0.744**
- Candidate count: **3**

This miss should be investigated before the final submission. Do not tune specifically to seed 5026; use it as a diagnostic case and then rerun the complete benchmark.

## Important distinction

These numbers are results on the team's **synthetic benchmark**, not on Applied Materials' hidden evaluation dataset. They should be presented that way in the final PPT.

## Final reproducibility requirement

Before the final ZIP is submitted, rerun:

```powershell
python -m evaluation.run_eval
```

and commit the resulting `evaluation/results/summary.json`, `summary.md`, `eval_log.csv`, and failure images together so that the reported metrics and per-case log come from the same run.
