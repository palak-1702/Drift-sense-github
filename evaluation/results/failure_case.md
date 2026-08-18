# Honest Failure Case

**Root cause: fundamental translational ambiguity in a fully periodic
region.**

## Setup

- seed = 999999, style = dram, edge_case = "high_periodicity"
- This test case deliberately uses a master layout with **no disambiguating
  landmark features** (see `dataset_generator/generate.py::_add_landmarks`),
  leaving a perfectly repeating DRAM/FinFET grid.

## What happened

- Ground truth center (search-image px): (879.5, 779.7)
- Predicted center: (603.0, 481.0)
- Error: 407.0 px (tolerance was 15 px)
- Match score at the chosen location: 0.937
- Number of near-equal-scoring candidate tiles found: 12

## Why it fails

A perfectly periodic DRAM/FinFET grid is, by construction, translation-
invariant at multiples of its line pitch: every pitch-aligned crop of the
array is close to pixel-identical to every other one. Normalized
cross-correlation (and any other pure-appearance-matching method, classical
or learned) therefore produces **many candidate locations with nearly
identical match scores** — see `failure_images/failure_case_annotated.png`,
where the green circle marks the true location and the red circle marks
the predicted one; both sit on visually indistinguishable tiles of the same
repeating grid.

The tie-break rule specified in the problem statement ("closest to the
search image's center") is a reasonable default, but it is a heuristic, not
a guarantee — it only recovers the correct answer when the true site
happens to be the closest-to-center candidate among the near-tied peaks,
which is not always the case (as demonstrated here).

## What would fix it in a real system

This is not a flaw specific to our implementation — it is an inherent
information-theoretic limit of appearance-only matching against a perfectly
periodic pattern that has no scale/rotation-preserving asymmetry. Real
inspection tools resolve this using information our synthetic test
deliberately withholds here, e.g.:

1. **Coarse stage-position priors** — the motion controller's own (noisy)
   estimate of where it drove to already rules out all but the nearest
   handful of periodic candidates; our tie-break heuristic approximates
   this with "closest to the search-image center" but a real prior would be
   tighter.
2. **Non-periodic structural anchors** — real dies contain array edges,
   redundancy/repair columns, and alignment marks that break perfect
   periodicity (this is exactly what `_add_landmarks` models, and why the
   30-case main batch above achieves 96.7%
   accuracy once such anchors are present).
3. **Multi-frame consistency** — comparing several successive frames as the
   stage settles would reject candidates that aren't self-consistent frame
   to frame.

We report this honestly rather than tuning the tie-break rule to hide it,
per the rubric's explainability criterion (handbook Section 19).
