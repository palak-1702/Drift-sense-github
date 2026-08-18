"""
test_basic.py — Lightweight regression/sanity tests (Section 15.4).

Run with:  pytest tests/ -v
"""

import numpy as np
import pytest

from dataset_generator.generate import generate_pair, IMG_SIZE
from dataset_generator.validate import validate_pair
from localization.localize import localize


@pytest.mark.parametrize("style", ["dram", "finfet"])
def test_generate_pair_shapes_and_dtype(style):
    ref, search, gt = generate_pair(seed=1, style=style)
    assert ref.shape == (IMG_SIZE, IMG_SIZE)
    assert search.shape == (IMG_SIZE, IMG_SIZE)
    assert ref.dtype == np.uint8
    assert search.dtype == np.uint8
    gx, gy = gt
    assert 0 <= gx < IMG_SIZE
    assert 0 <= gy < IMG_SIZE


def test_generate_pair_is_reproducible():
    ref1, search1, gt1 = generate_pair(seed=123)
    ref2, search2, gt2 = generate_pair(seed=123)
    assert np.array_equal(ref1, ref2)
    assert np.array_equal(search1, search2)
    assert gt1 == gt2


def test_generate_pair_different_seeds_differ():
    ref1, _, _ = generate_pair(seed=1)
    ref2, _, _ = generate_pair(seed=2)
    assert not np.array_equal(ref1, ref2)


def test_validate_pair_passes_on_fresh_data():
    ref, search, gt = generate_pair(seed=7)
    result = validate_pair(ref, search, gt)
    assert result.gt_within_bounds
    assert result.ncc_score > 0.2, f"expected the (noisy) pattern to still correlate, got {result.ncc_score}"


def test_localize_returns_valid_output_shape():
    ref, search, gt = generate_pair(seed=7)
    x, y, score = localize(ref, search)
    assert isinstance(x, float) and isinstance(y, float)
    assert 0 <= x <= IMG_SIZE and 0 <= y <= IMG_SIZE
    assert -1.01 <= score <= 1.01


def test_localize_regression_batch_within_tolerance():
    """Fixed regression batch (Section 15.4): a small set of known-easy
    seeds (landmark-bearing, default noise) should localize within a loose
    tolerance. This is the "did a change break the baseline?" smoke test —
    the full accuracy claim is evaluated by evaluation/run_eval.py."""
    tolerance = 30.0
    seeds = [5001, 5003, 5005]  # non near-border / non high-noise indices from the main eval batch
    hits = 0
    for seed in seeds:
        ref, search, gt = generate_pair(seed=seed, style="dram" if seed % 2 else "finfet")
        x, y, score = localize(ref, search)
        err = np.hypot(x - gt[0], y - gt[1])
        if err <= tolerance:
            hits += 1
    assert hits >= 2, "regression batch: fewer than 2/3 known-easy cases localized within tolerance"


def test_localize_runtime_is_practical():
    import time
    ref, search, gt = generate_pair(seed=42)
    t0 = time.perf_counter()
    localize(ref, search)
    dt = time.perf_counter() - t0
    assert dt < 3.0, f"localize() took {dt:.2f}s, expected well under 3s for a 1000x1000 pair"
