# Citations

Every augmentation / noise / structural choice in `dataset_generator/` is
mapped below to the public source(s) that justify it, per the FAQ's
literature-grounding requirement (30% of score). All sources are public
(patents, peer-reviewed papers, or public technical pages) — no proprietary
fab data was used anywhere in this project.

---

## DRAM structural geometry

**Claim:** DRAM cell arrays are built from evenly-pitched horizontal word
lines and vertical bit lines crossing at right angles, with a contact/via at
(nearly) every intersection, and the array pitch is conventionally expressed
in multiples of the minimum lithographic feature size, F.

**Used in:** `dataset_generator/layouts_dram.py` — the `pitch`, `line_width`,
and contact/via `dot_radius` parameters, and the perpendicular word-line /
bit-line grid structure itself.

**Sources:**
1. US Patent 6,333,866 — *Semiconductor device array having dense memory
   cell array and hierarchical bit line scheme* — describes word-line pitch
   of 2F and bit-line-contact pitch of 4F (column direction) / 2F (row
   direction) in a DRAM array.
   https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/6333866
2. US Patent 6,519,174 B2 — *Early write DRAM architecture with vertically
   folded bitlines* — describes the canonical 2F word-line-pitch / 4F
   bit-line-pitch folded-bitline DRAM cell (8F² cell area) and the general
   word-line/bit-line pitch relationship used to size a DRAM cell.
   https://patents.google.com/patent/US6519174
3. US Patent 6,282,113 — *Four F-squared gapless dual layer bitline DRAM
   array architecture* — defines "pitch" explicitly as line width plus
   inter-line spacing, and discusses 2F/3F pitch tradeoffs for bitlines and
   wordlines, which motivated using a single tunable `pitch` parameter
   (rather than independent, unrelated word-line/bit-line spacings) in our
   generator.
   https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/6282113

---

## FinFET structural geometry

**Claim:** A FinFET array, viewed top-down, is a dense set of parallel,
evenly-pitched vertical fins crossed by one or two horizontal gate bars;
fin pitch is a first-order density/parasitics driver, and fin width is
typically a fraction of the pitch.

**Used in:** `dataset_generator/layouts_finfet.py` — the `fin_pitch`,
`fin_width`, and `n_gate_bars` / `gate_bar_width` parameters.

**Sources:**
4. *FinFET technology: a comprehensive review on materials, structures,
   fabrication, and device performance* (2026 review) — explicitly discusses
   "fin pitch" as the distance between fins, its direct effect on
   integration density, and its trade-off against parasitic capacitance —
   the basis for treating fin pitch as the primary tunable geometric
   parameter of our generator.
   https://www.researchgate.net/publication/399872286
5. *Design of FinFET* — reports SEM-measured fin widths on the order of
   ~10 nm with high aspect ratio, and describes wider FinFET devices as
   being built from multiple parallel fins between source and drain —
   supporting the "dense parallel fin lines" structural model used here.
   https://www.researchgate.net/publication/373862777
6. US Patent 9,478,540 — *Adaptive fin design for FinFETs* — confirms the
   standard top-down description of a FinFET array as a plurality of
   parallel semiconductor fins with a defined fin pitch, crossed by a gate
   electrode/gate dielectric structure — the basis for the single/double
   horizontal "gate bar" crossing the fins in our drawing code.
   https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/9478540

---

## SEM noise model (shot noise + Gaussian sensor noise)

**Claim:** SEM image noise is dominated by a signal-dependent Poisson
("shot") noise process (from the discrete arrival of secondary electrons at
the detector), not a fixed-variance Gaussian process, though an additional
roughly signal-independent Gaussian component from the detector/amplifier
electronics is also present and commonly modelled alongside it.

**Used in:** `dataset_generator/noise.py::add_shot_noise` (Poisson-process
noise, `peak_electron_count` controls the effective SNR) and
`::add_gaussian_noise` (additive sensor/read noise).

**Sources:**
7. *Poisson shot noise parameter estimation from a single scanning electron
   microscopy image* — states explicitly that SEM noise "stems from a
   Poisson process and is not Gaussian but depends on the signal level,"
   and that SEM has an extremely low signal-to-noise ratio leading to a
   high level of shot noise.
   https://www.researchgate.net/publication/258813850
8. *Scanning Electron Microscope Image Signal-to-Noise Ratio Monitoring*
   (HAL open archive) — derives the SEM shot-noise model from Poisson
   statistics of primary/secondary electron emission, and notes the
   Gaussian distribution is a good approximation only once the mean signal
   is large (µ > 10); also documents an independent, additive noise
   contribution from the detection/recording electronics — the basis for
   layering Gaussian sensor noise on top of Poisson shot noise rather than
   using either alone. Cites Reimer, *Scanning Electron Microscopy: Physics
   of Image Formation and Microanalysis* (Springer, 1998) as the standard
   SEM-physics reference.
   https://hal.science/hal-01051309/document
9. *Bayesian Deconvolution of Scanning Electron Microscopy Images Using
   Point-spread Function Estimation and Non-local Regularization* (arXiv) —
   models the acquired SEM image as a mixed Poisson-Gaussian noise process
   applied to the latent (clean) image, i.e. exactly the
   "Poisson-then-Gaussian" composition implemented in
   `noise.py::apply_sem_noise`.
   https://arxiv.org/pdf/1810.09739

---

## SEM edge brightening

**Claim:** Real secondary-electron SEM images show elevated brightness near
topographic edges/corners because more secondary electrons escape the
sample near an edge than from a flat surface — an "edge effect."

**Used in:** `dataset_generator/noise.py::add_edge_brightening` (Sobel
gradient-magnitude-weighted brightness boost).

**Sources:**
10. *On Determination Method for Resolution of Secondary Electron Images in
    Scanning Electron Microscopy* (Advanced Science, 2026) — explicitly
    describes the SEM "edge effect": "the gray value is elevated at the
    edges" of imaged particles, and provides a simulation model for it used
    to generate synthetic SEM images with realistic edge contrast — directly
    motivating our gradient-magnitude-based edge-brightening implementation.
    https://advanced.onlinelibrary.wiley.com/doi/10.1002/advs.202519630

---

## Independent per-image noise (reference vs. search)

**Claim:** Because the reference and search images represent two physically
separate captures (different time, possibly different stage position/scan),
their sensor noise instances must be independent random draws, not the same
noise pattern reused on both.

**Used in:** `dataset_generator/generate.py::generate_pair` — separate
`ref_seed` / `search_seed` passed to `noise.apply_sem_noise`.

**Source:** this is a direct requirement stated in the problem statement's
own FAQ / sample prompt ("independent grayscale sensor noise on each image
(don't reuse the same noise on both — they're two separate captures)"), and
is physically consistent with the Poisson shot-noise model in sources
[7]-[9] above, where each acquisition draws an independent Poisson sample
per pixel.

---

## Small stage-rotation augmentation

**Claim:** A real inspection tool's motion stage is never perfectly
re-registered to the die's coordinate grid; a small residual rotation
between successive captures of "the same" location is a physically
reasonable drift/vibration effect, distinct from pure translational drift.

**Used in:** `dataset_generator/generate.py::_apply_stage_rotation`
(small, bounded rotation of the master layout before cropping).

**Source:** motivated directly by the handbook/problem-statement's own
description of drift, vibration, and thermal effects (Section 1.3) as the
physical error sources causing navigation error; a small rotational
component is a standard way such stage errors are modelled in metrology
literature generally. Kept intentionally small (+/- 2.5 degrees by default)
so it perturbs but does not destroy the periodic structure being tested.

---

## Sparse structural "landmark" features (periodicity-breaking)

**Claim:** A perfectly infinite periodic array is fundamentally
translation-ambiguous (ambiguous by definition, not just "hard"); real dies
are not perfectly infinite periodic arrays — array edges, redundancy/repair
structures, and process-induced local defects all provide real,
non-periodic anchors that a real localization system can exploit.

**Used in:** `dataset_generator/generate.py::_add_landmarks`.

**Source:** this is a structural-realism argument grounded in the same DRAM
patent literature cited above ([1]-[3]), all of which describe finite
arrays with edge/redundancy structures, not literal infinite tiling; it is
also directly responsible for, and honestly documented alongside, the
project's stated failure case (`evaluation/results/failure_case.md`) — see
`research/dram_finfet_structure_notes.md` Section on "why arrays are not
perfectly periodic in practice" for the full discussion.

11. *Review of Wafer Surface Defect Detection Methods* (Electronics, MDPI,
    2023) — identifies particle contamination as one of the two dominant
    real, unpatterned-wafer defect classes (alongside scratches), and
    depicts it as a roughly circular/blob-shaped bright anomaly on the
    wafer surface — the direct structural basis for modelling our
    periodicity-breaking landmarks as soft-edged circular particles rather
    than arbitrary shapes.
    https://www.mdpi.com/2079-9292/12/8/1787

