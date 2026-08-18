# Presentation

The final presentation should cover the following story:

1. **Problem** — navigation error during repeated semiconductor inspection.
2. **Input/Output** — 100× reference + 10× search, both 1000×1000; output center `(x, y)`.
3. **Why hard** — scale difference, periodic DRAM/FinFET structures, SEM noise, visually similar regions.
4. **Synthetic data** — continuous master layout, reference crop, 10× downsampled search image, independent SEM noise.
5. **Localization** — multi-scale NCC and periodicity-aware candidate handling.
6. **Results** — 30-case synthetic benchmark, 96.7% within 15 px, runtime, error distribution.
7. **Honest failure** — fully periodic region and why appearance-only matching cannot uniquely identify the absolute tile.
8. **Research basis** — structure/noise/edge-effect citations from `research/citations.md`.
9. **Future improvements** — stronger learned features, stage-position priors, multi-frame consistency, and more realistic structural anchors.

Do not describe the synthetic benchmark result as performance on Applied Materials' hidden test set.
