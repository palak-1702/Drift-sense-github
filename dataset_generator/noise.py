"""
noise.py — SEM-style noise modelling (VLSI Engineer 2, per VLSI Engineer 1's
research in research/sem_noise_notes.md).

Implements the two noise families consistently reported for SEM imaging in
the public literature (see research/citations.md, sources [5]-[9]):

1. Shot noise — the discrete, random arrival of (secondary) electrons at the
   detector is fundamentally a Poisson process whose variance scales with the
   local signal level, not a fixed-variance Gaussian process.
2. Additive Gaussian sensor/read noise — electronic noise from the detector
   and amplification chain, roughly signal-independent.

It also implements SEM-style edge brightening: real secondary-electron
images show elevated brightness near topographic edges because more
secondary electrons escape near an edge/corner than from a flat surface.

Critically, per the FAQ ("independent grayscale sensor noise on each image
— don't reuse the same noise on both") and Section 9.5 of the handbook, the
reference and search images must each get their OWN independent noise
instance — never the same noise pattern copied onto both.
"""

from __future__ import annotations

import numpy as np
from scipy.ndimage import sobel, gaussian_filter


def add_edge_brightening(img: np.ndarray, strength: float = 0.18, sigma: float = 1.2) -> np.ndarray:
    """Brighten pixels near strong intensity edges (mimics SE edge contrast).

    A Sobel gradient magnitude map is used as a proxy for "how close to a
    topographic edge" a pixel is — a simple, well-understood approximation
    of the edge-contrast effect described in research/sem_noise_notes.md.
    """
    gx = sobel(img, axis=1)
    gy = sobel(img, axis=0)
    grad_mag = np.hypot(gx, gy)
    grad_mag = grad_mag / (grad_mag.max() + 1e-8)
    grad_mag = gaussian_filter(grad_mag, sigma=sigma)
    return np.clip(img + strength * grad_mag, 0.0, 1.0)


def add_shot_noise(img: np.ndarray, peak_electron_count: float = 60.0, rng: np.random.Generator | None = None) -> np.ndarray:
    """Signal-dependent Poisson ("shot") noise.

    `peak_electron_count` controls the effective number of detected
    electrons at full brightness (1.0) — lower values => noisier image,
    matching the documented low-signal-to-noise-ratio regime of SEM imaging
    (research/citations.md, source [5]).
    """
    rng = rng or np.random.default_rng()
    scaled = np.clip(img, 0.0, 1.0) * peak_electron_count
    noisy_counts = rng.poisson(scaled).astype(np.float32)
    return np.clip(noisy_counts / peak_electron_count, 0.0, 1.0)


def add_gaussian_noise(img: np.ndarray, std: float = 0.03, rng: np.random.Generator | None = None) -> np.ndarray:
    """Additive, signal-independent Gaussian sensor/read noise."""
    rng = rng or np.random.default_rng()
    noisy = img + rng.normal(0.0, std, size=img.shape).astype(np.float32)
    return np.clip(noisy, 0.0, 1.0)


def apply_sem_noise(
    img: np.ndarray,
    peak_electron_count: float = 60.0,
    gaussian_std: float = 0.03,
    edge_strength: float = 0.18,
    edge_sigma: float = 1.2,
    seed: int | None = None,
) -> np.ndarray:
    """Full SEM noise pipeline: edge brightening -> shot noise -> read noise.

    Each call draws its own independent randomness (seeded separately per
    image by the caller) so the reference and search image never share a
    noise instance, per the FAQ's explicit requirement.
    """
    rng = np.random.default_rng(seed)
    out = add_edge_brightening(img, strength=edge_strength, sigma=edge_sigma)
    out = add_shot_noise(out, peak_electron_count=peak_electron_count, rng=rng)
    out = add_gaussian_noise(out, std=gaussian_std, rng=rng)
    return out
