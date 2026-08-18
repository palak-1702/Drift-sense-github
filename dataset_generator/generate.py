"""
generate.py — Dataset generator entry point (VLSI Engineer 2).

Public entry point:

    generate_pair(seed) -> (reference_img, search_img, ground_truth_xy)

This is the exact data-exchange contract (Section 7.3 / Section 9.7 of the
project handbook) that localization/ and evaluation/ are built against.

How the 10x scale relationship is produced (Section 2.3 / 9.1 of the
handbook):

  1. Draw one large, continuous "master" layout at native (100x) resolution,
     where 1 pixel == 1 nm. The master is 10000 x 10000 px, i.e. exactly 10x
     the linear size of the final 1000 x 1000 images — representing the same
     ~10 um x 10 um physical area the wide-search image must cover. Because
     the layout is periodic, the pattern naturally repeats across the master
     the way a real die repeats across a wafer.

  2. Reference image ("100x"): crop a random 1000x1000 window directly out
     of the master canvas at native resolution -> 1 px = 1 nm, ~1 um x 1 um
     field of view. This is our "needle".

  3. Search image ("10x"): resize (downsample) the ENTIRE 10000x10000
     master canvas down to 1000x1000 -> 1 px = 10 nm, ~10 um x 10 um field
     of view. The reference crop's location maps directly (divide by 10)
     into this smaller image, so the pattern reappears there shrunk by
     exactly 10x, at a known ground-truth pixel location. This is our
     "haystack".

  4. Independent SEM noise (noise.py) is applied separately to the
     reference and search images — never the same noise instance on both,
     per the FAQ. The search image is noisier by default (FAQ: "assume wide
     search image will be noisier in test data to check algorithm
     robustness").

Both output images are returned as uint8 grayscale NumPy arrays, matching
the "grayscale, 1000x1000 pixels" spec for both images in the problem
statement (Slide 5).
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Literal, Optional

import numpy as np
from PIL import Image
import cv2

from .layouts_dram import draw_dram_layout
from .layouts_finfet import draw_finfet_layout

Style = Literal["dram", "finfet"]

MASTER_SIZE = 10000     # native-resolution master canvas, px (== 10x IMG_SIZE)
IMG_SIZE = 1000          # both reference & search images are IMG_SIZE x IMG_SIZE
SCALE = MASTER_SIZE // IMG_SIZE  # 10x, per the problem statement


@dataclass
class GroundTruth:
    """Ground-truth location of the reference pattern's center inside the
    search image, in search-image pixel coordinates."""
    x: float
    y: float

    def as_tuple(self) -> tuple[float, float]:
        return (self.x, self.y)


def _add_landmarks(
    master: np.ndarray,
    rng: np.random.Generator,
    density_per_px2: float = 1.0 / 250_000,
    radius_range: tuple[int, int] = (35, 55),
) -> np.ndarray:
    """Sprinkle a sparse set of small, soft-edged "particle contamination"
    landmarks across the master canvas.

    Rationale: a perfectly infinite periodic grid is translation-ambiguous
    by definition — every `pitch`-aligned crop is pixel-identical, so no
    localization algorithm (classical or learned) could disambiguate it
    from image content alone. Real wafers are not perfectly infinite
    periodic arrays: particle contamination (airborne particles, slurry
    residue, handling contamination) is one of the most commonly documented
    real, unpatterned-wafer defect classes, and is consistently described
    and illustrated in the literature as a roughly circular/blob-shaped
    bright or dark anomaly (research/citations.md, source [11]) — so using
    sparse circular landmarks is a structurally realistic choice, not an
    arbitrary one, and doubles as the real-world non-periodic anchor a real
    inspection tool would exploit.

    Edges are softened with a radial falloff (rather than drawn as hard-
    edged disks) to match the diffuse appearance of a real particle under
    SEM imaging rather than looking like a synthetic marker.

    A reference crop that happens to contain a landmark is disambiguated;
    a crop from a landmark-free, fully periodic region remains genuinely
    ambiguous by construction — this is the honest, expected failure mode
    documented in evaluation/results/failure_case.md (handbook Sections
    3.3, 7.6, 9.7).
    """
    h, w = master.shape
    n = max(4, int(h * w * density_per_px2))
    out = master.copy()
    yy, xx = np.ogrid[:h, :w]
    for _ in range(n):
        cy = int(rng.integers(0, h))
        cx = int(rng.integers(0, w))
        r = int(rng.integers(*radius_range))
        bright = rng.random() < 0.5
        pad = r + 12
        y0, y1 = max(0, cy - pad), min(h, cy + pad)
        x0, x1 = max(0, cx - pad), min(w, cx + pad)
        dist = np.sqrt((yy[y0:y1, :] - cy) ** 2 + (xx[:, x0:x1] - cx) ** 2)
        # Soft radial falloff instead of a hard-edged disk -> diffuse,
        # particle-like appearance rather than a synthetic "sticker" look.
        falloff = np.clip(1.0 - (dist - r * 0.7) / (r * 0.5), 0.0, 1.0)
        target = 0.97 if bright else 0.03
        patch = out[y0:y1, x0:x1]
        out[y0:y1, x0:x1] = patch * (1 - falloff) + target * falloff
    return out


def _make_master(style: Style, rng: np.random.Generator) -> np.ndarray:
    """Draw one periodic master layout, with randomized (but bounded, plausible)
    structural parameters so successive calls produce visually varied samples,
    not one fixed pattern (per Section 9.2/9.3 "parameterize ... so multiple
    varied samples can be generated")."""
    if style == "dram":
        pitch = int(rng.integers(55, 95))
        line_width = max(3, int(round(pitch * rng.uniform(0.06, 0.10))))
        dot_radius = max(line_width + 2, int(round(pitch * rng.uniform(0.12, 0.18))))
        phase_x = int(rng.integers(0, pitch))
        phase_y = int(rng.integers(0, pitch))
        master = draw_dram_layout(
            MASTER_SIZE, MASTER_SIZE,
            pitch=pitch, line_width=line_width, dot_radius=dot_radius,
            phase_x=phase_x, phase_y=phase_y,
        )
    elif style == "finfet":
        fin_pitch = int(rng.integers(30, 55))
        fin_width = max(3, int(round(fin_pitch * rng.uniform(0.20, 0.30))))
        n_gate_bars = int(rng.integers(1, 3))
        gate_bar_width = int(rng.integers(70, 140))
        phase_x = int(rng.integers(0, fin_pitch))
        master = draw_finfet_layout(
            MASTER_SIZE, MASTER_SIZE,
            fin_pitch=fin_pitch, fin_width=fin_width,
            n_gate_bars=n_gate_bars, gate_bar_width=gate_bar_width,
            phase_x=phase_x,
        )
    else:
        raise ValueError(f"unknown style {style!r}, expected 'dram' or 'finfet'")
    return master


def _apply_stage_rotation(master: np.ndarray, max_deg: float, rng: np.random.Generator) -> np.ndarray:
    """Small rotation of the master layout, mimicking a slight stage/die
    rotation offset (an augmentation justified in research/citations.md —
    real inspection tools are never perfectly axis-aligned to the die grid).
    Kept small (a few degrees) so the periodic structure is preserved."""
    if max_deg <= 0:
        return master
    angle = rng.uniform(-max_deg, max_deg)
    h, w = master.shape
    center = (w / 2, h / 2)
    M = cv2.getRotationMatrix2D(center, angle, 1.0)
    rotated = cv2.warpAffine(
        master, M, (w, h),
        flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT,
    )
    return rotated


def generate_pair(
    seed: int,
    style: Optional[Style] = None,
    edge_case: Optional[str] = None,
    apply_rotation: bool = True,
    max_rotation_deg: float = 2.5,
    ref_noise_kwargs: Optional[dict] = None,
    search_noise_kwargs: Optional[dict] = None,
) -> tuple[np.ndarray, np.ndarray, tuple[float, float]]:
    """Generate one (reference, search, ground_truth_xy) triple.

    Parameters
    ----------
    seed : int
        Seed controlling every random choice in this pair (style choice if
        `style` is None, structural parameters, crop location, rotation,
        and noise) — fully reproducible.
    style : "dram" | "finfet" | None
        Which layout family to draw. If None, chosen randomly from the
        seed (participant's choice per the problem statement; both are
        judged equally).
    edge_case : None | "near_border" | "high_noise" | "high_periodicity"
        Optionally force a known-hard scenario, used by evaluation/run_eval.py
        to deliberately surface the honest failure case the rubric asks for
        (handbook Section 9.7 best practice).
    apply_rotation : whether to apply a small stage-rotation augmentation.
    max_rotation_deg : max +/- rotation in degrees.
    ref_noise_kwargs, search_noise_kwargs : override noise.apply_sem_noise
        keyword arguments for the reference / search image respectively.

    Returns
    -------
    reference_img : np.ndarray, uint8, shape (1000, 1000)
    search_img    : np.ndarray, uint8, shape (1000, 1000)
    ground_truth_xy : (x, y) float pixel coordinates in the SEARCH image of
        the reference pattern's center.
    """
    from . import noise as noise_mod  # local import avoids a cycle with validate.py

    rng = np.random.default_rng(seed)

    if style is None:
        style = "dram" if rng.random() < 0.5 else "finfet"

    master = _make_master(style, rng)
    if edge_case != "high_periodicity":
        master = _add_landmarks(master, rng)
    # edge_case == "high_periodicity": deliberately skip landmarks so the
    # master is left perfectly periodic -- the genuinely ambiguous case
    # used to document the honest failure mode (see docstring above).

    if apply_rotation:
        master = _apply_stage_rotation(master, max_rotation_deg, rng)

    # --- choose the reference crop location (native/master coordinates) ---
    margin = IMG_SIZE // 2  # keep a little room so rotation border doesn't leak in
    lo, hi = margin, MASTER_SIZE - IMG_SIZE - margin
    if edge_case == "near_border":
        # Deliberately place the crop close to the master's edge — a known
        # hard case (less periodic context available, higher chance the
        # rotate/reflect border padding leaks into the crop).
        rx = int(rng.choice([lo, hi]))
        ry = int(rng.integers(lo, hi))
    else:
        rx = int(rng.integers(lo, hi))
        ry = int(rng.integers(lo, hi))

    reference = master[ry: ry + IMG_SIZE, rx: rx + IMG_SIZE].copy()

    # --- build the search image: downsample the WHOLE master by SCALE ---
    search = cv2.resize(master, (IMG_SIZE, IMG_SIZE), interpolation=cv2.INTER_AREA)

    # ground truth: center of the reference crop, mapped into search coords
    gt_x = (rx + IMG_SIZE / 2.0) / SCALE
    gt_y = (ry + IMG_SIZE / 2.0) / SCALE

    # --- independent SEM noise, search image noisier by default ---
    ref_kwargs = dict(peak_electron_count=70.0, gaussian_std=0.02, edge_strength=0.18)
    search_kwargs = dict(peak_electron_count=35.0, gaussian_std=0.045, edge_strength=0.18)
    if edge_case == "high_noise":
        search_kwargs.update(peak_electron_count=14.0, gaussian_std=0.09)
    if ref_noise_kwargs:
        ref_kwargs.update(ref_noise_kwargs)
    if search_noise_kwargs:
        search_kwargs.update(search_noise_kwargs)

    ref_seed = int(rng.integers(0, 2**31 - 1))
    search_seed = int(rng.integers(0, 2**31 - 1))
    reference = noise_mod.apply_sem_noise(reference, seed=ref_seed, **ref_kwargs)
    search = noise_mod.apply_sem_noise(search, seed=search_seed, **search_kwargs)

    reference_u8 = np.clip(reference * 255.0, 0, 255).astype(np.uint8)
    search_u8 = np.clip(search * 255.0, 0, 255).astype(np.uint8)

    return reference_u8, search_u8, (gt_x, gt_y)


def save_pair(reference: np.ndarray, search: np.ndarray, out_dir: str, name: str) -> tuple[str, str]:
    """Save a generated pair as PNG files. Returns (ref_path, search_path)."""
    import os
    os.makedirs(out_dir, exist_ok=True)
    ref_path = os.path.join(out_dir, f"{name}_reference.png")
    search_path = os.path.join(out_dir, f"{name}_search.png")
    Image.fromarray(reference).save(ref_path)
    Image.fromarray(search).save(search_path)
    return ref_path, search_path


if __name__ == "__main__":
    # Mirrors the FAQ's "sample prompt": generate one example pair, save
    # both images, and print their sizes so a human can visually confirm the
    # shrunk pattern is genuinely visible before building anything more
    # sophisticated on top of it.
    t0 = time.time()
    ref, search, gt = generate_pair(seed=42)
    ref_path, search_path = save_pair(ref, search, "dataset_generator/samples", "example_0042")
    print(f"reference image: {ref.shape}, dtype={ref.dtype}, saved to {ref_path}")
    print(f"search image:    {search.shape}, dtype={search.dtype}, saved to {search_path}")
    print(f"ground truth (x, y) in search image: {gt}")
    print(f"generated in {time.time() - t0:.2f}s")
