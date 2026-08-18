"""
validate.py — Sanity checks on generated (reference, search, ground_truth)
triples (VLSI Engineer 2, Section 9.6 of the handbook).

Before handing data to the AI Engineer, confirm — visually and
programmatically — that the reference pattern really is present, correctly
shrunk by 10x, inside the corresponding search image at the recorded
ground-truth coordinates.
"""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np


@dataclass
class ValidationResult:
    ok: bool
    reasons: list[str]
    ncc_score: float
    gt_within_bounds: bool


def validate_pair(
    reference: np.ndarray,
    search: np.ndarray,
    ground_truth_xy: tuple[float, float],
    scale: int = 10,
    min_ncc: float = 0.25,
) -> ValidationResult:
    """Programmatic sanity check for one generated pair.

    Checks:
      1. Both images are 1000x1000 grayscale uint8 (matches the spec).
      2. The ground-truth (x, y) lies inside the search image bounds.
      3. The reference, downsampled by `scale` and centered at the
         ground-truth location, actually correlates well with that patch
         of the search image (i.e. the pattern really is visible there,
         not just recorded as a coordinate).
    """
    reasons: list[str] = []

    if reference.shape != (1000, 1000) or search.shape != (1000, 1000):
        reasons.append(f"unexpected shapes: ref={reference.shape}, search={search.shape} (expected (1000,1000))")
    if reference.dtype != np.uint8 or search.dtype != np.uint8:
        reasons.append(f"unexpected dtypes: ref={reference.dtype}, search={search.dtype} (expected uint8)")

    gt_x, gt_y = ground_truth_xy
    h, w = search.shape
    gt_within_bounds = (0 <= gt_x < w) and (0 <= gt_y < h)
    if not gt_within_bounds:
        reasons.append(f"ground truth ({gt_x:.1f}, {gt_y:.1f}) falls outside the search image bounds")

    # Downsample the reference the same way generate.py builds the search
    # image, and compare it (via normalized cross-correlation) against the
    # search-image patch centered on the ground truth.
    template = cv2.resize(reference, (reference.shape[1] // scale, reference.shape[0] // scale),
                           interpolation=cv2.INTER_AREA)
    th, tw = template.shape
    x0 = int(round(gt_x - tw / 2))
    y0 = int(round(gt_y - th / 2))
    x1, y1 = x0 + tw, y0 + th

    ncc_score = float("nan")
    if 0 <= x0 and 0 <= y0 and x1 <= w and y1 <= h:
        patch = search[y0:y1, x0:x1].astype(np.float32)
        templ = template.astype(np.float32)
        patch_n = (patch - patch.mean()) / (patch.std() + 1e-6)
        templ_n = (templ - templ.mean()) / (templ.std() + 1e-6)
        ncc_score = float(np.mean(patch_n * templ_n))
        if ncc_score < min_ncc:
            reasons.append(f"low NCC ({ncc_score:.3f} < {min_ncc}) between downsampled reference and search patch at ground truth")
    else:
        reasons.append("ground-truth patch window falls (partially) outside the search image")

    return ValidationResult(ok=(len(reasons) == 0), reasons=reasons, ncc_score=ncc_score, gt_within_bounds=gt_within_bounds)


if __name__ == "__main__":
    from .generate import generate_pair

    print("Running validate.py sanity check on 5 freshly generated pairs...\n")
    all_ok = True
    for seed in range(5):
        ref, search, gt = generate_pair(seed=seed)
        result = validate_pair(ref, search, gt)
        status = "OK" if result.ok else "FAIL"
        print(f"[seed={seed}] {status}  ncc={result.ncc_score:.3f}  gt={gt}")
        if not result.ok:
            all_ok = False
            for r in result.reasons:
                print(f"    - {r}")
    print("\nALL PASS" if all_ok else "\nSOME CHECKS FAILED")
