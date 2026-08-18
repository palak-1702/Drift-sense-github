"""
matching_classical.py — classical computer-vision localization core (AI Engineer).

Approach: multi-scale normalized cross-correlation (NCC) template matching.

Why multi-scale (Section 4.6 / 4.3 of the handbook): the problem statement
tells us the true scale ratio is 10x, but a robust solution should not
silently assume that number is exact — real drift/vibration/thermal effects
and any small calibration error could shift it slightly. We search a small
band of scales around 10x and keep the best-scoring one, which costs little
extra compute but adds real robustness.

Why periodicity handling (Sections 3.3, 4.1, 4.2, 4.6): DRAM/FinFET layouts
are highly periodic, so cv2.matchTemplate's single global-maximum response
is not reliable — many tiles score nearly as high as the true match. We
therefore find ALL local maxima above a relative threshold of the best
score, and apply the problem statement's tie-break rule: report whichever
candidate is closest to the CENTER of the search image (per the "Expected
Solution" slide, treated as authoritative — see handbook Section 3.3).

Why a denoising pre-filter (Section 4.4 of the handbook, "image
preprocessing before matching"): the search image is deliberately noisier
than the reference (independent Poisson shot noise + Gaussian sensor
noise, see dataset_generator/noise.py). Raw per-pixel noise adds variance
to the correlation score at every candidate location roughly equally, but
it disproportionately buries *small*, high-value discriminating
features — like the sparse particle-contamination landmarks used to break
periodicity (dataset_generator/generate.py::_add_landmarks) — under
noise, since their signal is spatially small to begin with. A light
Gaussian blur applied to both the template and the search image before
correlation (standard practice in template matching under noise) averages
out the independent per-pixel noise while preserving the larger-scale
periodic structure and the landmarks alike, materially improving
robustness without fabricating any information that wasn't already in the
image.
"""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np


@dataclass
class Candidate:
    x: float
    y: float
    score: float


@dataclass
class MatchResult:
    x: float
    y: float
    score: float
    scale: float
    n_candidates: int
    candidates: list[Candidate]


def _non_max_suppression(response: np.ndarray, template_shape: tuple[int, int], rel_thresh: float, max_peaks: int) -> list[tuple[int, int, float]]:
    """Return up to `max_peaks` local maxima of `response` with value >=
    rel_thresh * global_max, spaced at least one template-size apart (so we
    don't return many neighbouring pixels of the same physical peak)."""
    th, tw = template_shape
    best = float(response.max())
    if best <= 0:
        return [tuple(np.unravel_index(np.argmax(response), response.shape))[::-1] + (best,)]  # type: ignore
    thresh = best * rel_thresh

    resp = response.copy()
    peaks: list[tuple[int, int, float]] = []
    min_dist_y, min_dist_x = max(th // 2, 5), max(tw // 2, 5)

    for _ in range(max_peaks):
        idx = np.unravel_index(np.argmax(resp), resp.shape)
        val = float(resp[idx])
        if val < thresh:
            break
        y, x = idx
        peaks.append((x, y, val))
        y0, y1 = max(0, y - min_dist_y), min(resp.shape[0], y + min_dist_y + 1)
        x0, x1 = max(0, x - min_dist_x), min(resp.shape[1], x + min_dist_x + 1)
        resp[y0:y1, x0:x1] = -np.inf

    if not peaks:
        idx = np.unravel_index(np.argmax(response), response.shape)
        peaks = [(idx[1], idx[0], float(response[idx]))]
    return peaks


def match_multiscale(
    reference: np.ndarray,
    search: np.ndarray,
    expected_scale: float = 10.0,
    scale_search_frac: float = 0.15,
    n_scales: int = 5,
    rel_thresh: float = 0.92,
    max_peaks: int = 12,
    denoise_sigma: float = 1.8,
) -> MatchResult:
    """Locate `reference` inside `search`, accounting for the known
    approximate downscale factor between them.

    Parameters
    ----------
    reference, search : grayscale uint8 arrays (search is the "haystack").
    expected_scale : nominal ratio (search px covers `expected_scale`x more
        physical distance per pixel than reference px) — 10.0 per the
        problem statement.
    scale_search_frac : search +/- this fraction around `expected_scale`
        (e.g. 0.15 -> scales from 8.5x to 11.5x) to be robust to small
        calibration error, per handbook Section 7.4.
    n_scales : number of scales to try in that band.
    rel_thresh : local maxima must score >= rel_thresh * best score to be
        considered a candidate tile (periodicity handling).
    max_peaks : cap on candidate peaks considered per scale.
    denoise_sigma : std-dev (in px) of the Gaussian blur applied to both the
        resized template and the search image before correlation, to
        suppress independent per-pixel sensor noise (see module docstring).
        Set to 0 to disable.
    """
    search_f = search.astype(np.float32)
    if denoise_sigma > 0:
        search_f = cv2.GaussianBlur(search_f, (0, 0), denoise_sigma)
    best: MatchResult | None = None

    scales = np.linspace(expected_scale * (1 - scale_search_frac),
                          expected_scale * (1 + scale_search_frac), n_scales)

    for scale in scales:
        th = max(8, int(round(reference.shape[0] / scale)))
        tw = max(8, int(round(reference.shape[1] / scale)))
        if th >= search.shape[0] or tw >= search.shape[1]:
            continue
        template = cv2.resize(reference, (tw, th), interpolation=cv2.INTER_AREA).astype(np.float32)
        if denoise_sigma > 0:
            template = cv2.GaussianBlur(template, (0, 0), denoise_sigma)

        response = cv2.matchTemplate(search_f, template, cv2.TM_CCOEFF_NORMED)
        peaks = _non_max_suppression(response, (th, tw), rel_thresh, max_peaks)

        candidates = [Candidate(x=px + tw / 2.0, y=py + th / 2.0, score=score) for px, py, score in peaks]
        top_score = max(c.score for c in candidates)

        if best is None or top_score > best.score:
            cx, cy = search.shape[1] / 2.0, search.shape[0] / 2.0
            chosen = min(candidates, key=lambda c: (c.x - cx) ** 2 + (c.y - cy) ** 2) \
                if len(candidates) > 1 else candidates[0]
            best = MatchResult(
                x=chosen.x, y=chosen.y, score=top_score, scale=float(scale),
                n_candidates=len(candidates), candidates=candidates,
            )

    assert best is not None, "no valid scale produced a template smaller than the search image"
    return best
