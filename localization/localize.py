"""
localize.py — Localization entry point (AI Engineer).

Public entry point (the exact contract evaluation/run_eval.py and the final
submission depend on):

    localize(reference_img, search_img) -> (center_x, center_y, score)

Method: classical multi-scale normalized cross-correlation with
periodicity-aware tie-breaking (see matching_classical.py for the full
rationale and docstrings). A classical approach was chosen over a learned
one because, per handbook Section 7.5, a well-tuned classical baseline
should exist and be proven sufficient before investing in deep learning —
and for this problem (known approximate scale, well-defined periodic
structure, moderate noise) multi-scale NCC with a center-proximity tie
break meets the accuracy/runtime bar without needing training data.

An optional deep-learning hook (matching_dl.py) is provided but not the
primary path — see docs/methods_writeup.md for the full discussion,
including when a learned approach would be worth the investment.
"""

from __future__ import annotations

import numpy as np

from .matching_classical import match_multiscale, MatchResult


def localize(
    reference_img: np.ndarray,
    search_img: np.ndarray,
    expected_scale: float = 10.0,
    return_details: bool = False,
) -> tuple[float, float, float] | MatchResult:
    """Find the center (x, y) of `reference_img` inside `search_img`.

    Parameters
    ----------
    reference_img : np.ndarray, grayscale, uint8 (or convertible), shape
        (H, W) — the small, high-resolution ("100x") capture.
    search_img : np.ndarray, grayscale, uint8 (or convertible), shape
        (H, W) — the larger-area, lower-resolution ("10x") capture that
        contains the reference pattern shrunk by `expected_scale`.
    expected_scale : nominal zoom ratio between the two captures (10.0
        per the problem statement).
    return_details : if True, return the full MatchResult (includes the
        chosen scale, all candidate peaks considered, etc.) instead of the
        plain (x, y, score) tuple.

    Returns
    -------
    (center_x, center_y, score) : predicted pixel location of the reference
        pattern's center within `search_img`, and the NCC match score
        (higher is a more confident match; roughly in [-1, 1]).
    """
    reference_img = np.asarray(reference_img)
    search_img = np.asarray(search_img)
    if reference_img.ndim == 3:
        reference_img = reference_img.mean(axis=2).astype(np.uint8)
    if search_img.ndim == 3:
        search_img = search_img.mean(axis=2).astype(np.uint8)

    result = match_multiscale(reference_img, search_img, expected_scale=expected_scale)

    if return_details:
        return result
    return result.x, result.y, result.score
