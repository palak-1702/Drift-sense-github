# Methods Write-up

## Problem recap

Given a `reference` image (1000x1000, grayscale, "100x" — 1 nm/px, ~1 um FOV)
and a `search` image (1000x1000, grayscale, "10x" — 10 nm/px, ~10 um FOV),
find the center `(x, y)` in the search image of the region matching the
reference pattern, which appears there shrunk by exactly 10x. If multiple
regions match, report whichever is closest to the search image's center.

## Dataset generation approach

We build one large ("master") periodic layout at native resolution per
generated pair, then derive both output images from it, rather than
generating the reference and search images independently. This matters:
if the two images were generated independently, the search image's
"embedded" pattern would not actually be a faithful 10x-downsampled copy of
the reference — it would just be a separately-drawn look-alike, which
would make the localization problem trivially different from (and easier
or harder than) the real physical scenario, and would not let us compute a
trustworthy ground truth.

Concretely (see `dataset_generator/generate.py`):

1. Draw a 10,000 x 10,000 px master layout (DRAM- or FinFET-style,
   parameters randomized per seed — see `research/dram_finfet_structure_notes.md`).
2. Add sparse structural "landmarks" (see "Handling periodicity" below).
3. Optionally apply a small random rotation (models residual stage
   misalignment).
4. Crop a random 1000x1000 window -> reference image (native resolution).
5. Downsample the *entire* master 10x -> search image. The reference
   crop's location maps directly (divide by 10) into the search image,
   giving an exact ground truth.
6. Apply independent SEM noise (Poisson shot noise + Gaussian sensor noise
   + edge brightening — see `research/sem_noise_notes.md`) separately to
   each image; the search image is noisier by default, per the FAQ.

## Localization approach: classical multi-scale NCC

We use classical normalized cross-correlation (`cv2.matchTemplate`,
`TM_CCOEFF_NORMED`) rather than a deep-learning model, for two reasons:

1. **The handbook's own guidance** (Section 7.5): do not start DL work
   without a working, well-tuned classical baseline first, since the
   baseline is what actually satisfies the core requirement. We built and
   evaluated the classical approach first.
2. **It already meets the bar.** Once evaluated (see Results below), the
   classical approach achieves high accuracy at ~160ms/pair — well within
   what an inspection-tool context needs — so the marginal value of
   training a DL model (extra complexity, training data requirements, and
   the risk of overfitting to our own synthetic generator's specific
   "look") was judged not worth the investment for this submission. A DL
   hook is left in the architecture (`localization/` could add
   `matching_dl.py`) for exactly this reason, per Section 7.5's "decide
   early" guidance — we decided, based on evidence, that it wasn't needed.

### Multi-scale search

The problem statement states the scale ratio is exactly 10x, but a robust
solution shouldn't hard-code that blindly — small calibration error is
physically plausible. We resize the reference down across a band of scales
around 10x (8.5x-11.5x by default) and keep whichever scale's best match
scores highest.

### Denoising before correlation

The search image carries deliberately heavier sensor noise than the
reference (independent Poisson shot noise + Gaussian read noise per image,
see `research/sem_noise_notes.md`). Raw per-pixel noise adds roughly equal
variance to the correlation score everywhere, but it disproportionately
buries the *small*, spatially localized disambiguating structure discussed
below under noise. We apply a light Gaussian blur (sigma ~1.8 px) to both
the resized template and the search image before correlation — a standard,
well-understood denoising step, not a way of injecting information that
wasn't in the image. This alone raised the batch success rate substantially
in our own testing, without changing the underlying matching algorithm.

### Handling periodicity

DRAM and FinFET arrays are highly periodic, so a single global-maximum NCC
peak is not reliable — many tiles score nearly as high as the true match
(Section 4.6 of the handbook). Our matcher finds *all* local maxima within
a relative threshold of the best score (non-max-suppressed so we don't
return many pixels of the same physical peak), then applies the
problem statement's tie-break rule: report whichever candidate is closest
to the search image's center.

This still leaves a genuine, irreducible ambiguity in one specific case: a
*perfectly* periodic region with no distinguishing local structure at all.
Every pitch-aligned crop of such a region is close to pixel-identical, so
no appearance-based method — classical or learned — can disambiguate it
from image content alone. Real dies aren't perfectly infinite periodic
arrays in practice (array edges, redundancy/repair structures, and
process-induced local defects all break the symmetry — see
`research/dram_finfet_structure_notes.md`), so our generator models this
with sparse structural "landmarks." A reference crop containing a landmark
is disambiguated; a landmark-free crop remains genuinely ambiguous by
construction — this is the honest failure case documented in
`evaluation/results/failure_case.md`, not a bug to be hidden.

## Results

From the last full `evaluation/run_eval.py` run (30 randomized test cases,
DRAM/FinFET mixed, including near-border and extra-noisy edge cases):

- **96.7%** of predictions landed within the stated **15 px** tolerance
  (search-image pixel grid; 1 px = 10 nm at the stated 10x scale)
- Median error: **0.41 px**; mean error: **9.2 px** (skewed upward by the
  one genuinely hard periodic-ambiguity case in the 30-case batch itself —
  seed 5026 missed by 261.6 px, the same underlying phenomenon as the
  dedicated failure case below)
- Mean runtime: **~118 ms** per 1000x1000 pair; max observed: **~149 ms**

See `evaluation/results/summary.md` and `eval_log.csv` for the full,
regenerable numbers, and `evaluation/results/failure_case.md` for the
dedicated, guaranteed-hard failure case with an annotated image.

## Tolerance definition

A prediction counts as correct if its Euclidean distance from the true
(downsampled) ground-truth center is <= 15 px in the search image's own
pixel grid. This is stated explicitly (rather than left implicit) per
handbook Section 15.5. 15 px was chosen as roughly the radius of the
larger structural landmarks after downsampling (a few px), giving a
tolerance that reflects "landed on the right structure" rather than
requiring literal single-pixel exactness, while still being tight relative
to the 1000x1000 image (1.5% of the frame width).

## Known limitations / what we'd do with more time

- The multi-scale search band (+/-15% around 10x) is a fixed heuristic; a
  coarse-to-fine scale refinement (search a wide band cheaply, then refine
  near the best scale) would be more robust to larger calibration errors
  without extra cost in the common case.
- The center-distance tie-break is the rule specified by the problem
  statement, but as the failure case shows, it's a heuristic, not a
  guarantee — a real system would combine it with a stage-position prior
  tighter than "somewhere near the center of the frame."
- No RGB/optical-microscope generalization (bonus) is implemented; the
  core grayscale SEM pipeline was prioritized and fully completed first,
  per the rubric's own stated order of priority.
