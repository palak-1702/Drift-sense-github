"""
layouts_finfet.py — FinFET-style periodic layout generator (VLSI Engineer 2)

Draws a synthetic top-down view of a FinFET array: a dense set of parallel
vertical fin lines crossed by one or two horizontal gate bars, matching the
generic structural description in public FinFET review literature (see
research/citations.md and research/dram_finfet_structure_notes.md).

Purely generic/public structural knowledge is used (parallel-fin grid with a
fixed pitch, crossed by gate bars) — no proprietary fab data.
"""

from __future__ import annotations

import numpy as np


def draw_finfet_layout(
    height: int,
    width: int,
    fin_pitch: int = 40,
    fin_width: int = 10,
    n_gate_bars: int = 2,
    gate_bar_width: int = 90,
    fin_intensity: float = 0.85,
    gate_intensity: float = 0.45,
    background: float = 0.15,
    phase_x: int = 0,
    gate_phase_y: int | None = None,
) -> np.ndarray:
    """Render a periodic FinFET fin/gate-bar array.

    Parameters
    ----------
    height, width : canvas size in pixels (1 px == 1 nm, native resolution).
    fin_pitch : spacing between neighbouring parallel fins, in pixels.
        Public FinFET literature reports fin pitch as a key density/parasitic
        driver (research/citations.md, source [4]); we use a generic,
        illustrative pixel pitch rather than a specific node's real value.
    fin_width : stroke width of each vertical fin.
    n_gate_bars : number of horizontal gate bars crossing the fins (1 or 2,
        per the FAQ's sample-prompt description).
    gate_bar_width : thickness of each gate bar, in pixels.
    fin_intensity, gate_intensity, background : grayscale levels in [0, 1].
    phase_x : pixel offset of the fin grid origin.
    gate_phase_y : optional fixed y position for the first gate bar; if None,
        gate bars are evenly distributed across the canvas height.

    Returns
    -------
    np.ndarray, shape (height, width), dtype float32, values in [0, 1].
    """
    if fin_pitch <= 0:
        raise ValueError("fin_pitch must be positive")
    if n_gate_bars < 1:
        raise ValueError("n_gate_bars must be >= 1")

    canvas = np.full((height, width), background, dtype=np.float32)

    # Parallel vertical fins (drawn first, gate bars drawn as a separate,
    # slightly lower-intensity band so the crossing is visually distinct —
    # matching the "fins crossed by gate bar(s)" description).
    x_idx = (np.arange(width) - phase_x) % fin_pitch
    fin_cols = x_idx < fin_width
    canvas[:, fin_cols] = fin_intensity

    # One or two horizontal gate bars, evenly spaced.
    if gate_phase_y is None:
        centers = np.linspace(height / (n_gate_bars + 1), height * n_gate_bars / (n_gate_bars + 1), n_gate_bars)
    else:
        step = height // (n_gate_bars + 1)
        centers = np.array([gate_phase_y + i * step for i in range(n_gate_bars)])

    for c in centers:
        y0 = int(max(0, c - gate_bar_width / 2))
        y1 = int(min(height, c + gate_bar_width / 2))
        band = canvas[y0:y1, :]
        # Gate bar overlays fins with a blended, slightly different tone so
        # the crossing itself remains visible (as in real top-down SEM shots
        # where the gate material contrasts with the fin sidewalls).
        canvas[y0:y1, :] = np.where(
            band >= fin_intensity - 1e-3,
            (fin_intensity + gate_intensity) / 2.0,
            gate_intensity,
        )

    return np.clip(canvas, 0.0, 1.0)
