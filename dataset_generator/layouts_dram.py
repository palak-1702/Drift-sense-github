"""
layouts_dram.py — DRAM-style periodic layout generator (VLSI Engineer 2)

Draws a synthetic top-down view of a DRAM memory-cell array: evenly spaced
horizontal word lines and vertical bit lines crossing at right angles, with a
small contact/via dot at every intersection. This mimics the physical layout
described in publicly available DRAM patent literature and textbooks (see
research/citations.md and research/dram_finfet_structure_notes.md).

Everything here is drawn purely from public, generic structural knowledge
(line/via grid with a fixed pitch) — no proprietary fab data of any kind is
used or required.

All functions are vectorised with NumPy so a large "master" canvas (needed to
give the pattern room to repeat naturally, see generate.py) can be produced
quickly.
"""

from __future__ import annotations

import numpy as np


def draw_dram_layout(
    height: int,
    width: int,
    pitch: int = 70,
    line_width: int = 6,
    dot_radius: int = 10,
    line_intensity: float = 0.55,
    dot_intensity: float = 0.95,
    background: float = 0.12,
    phase_x: int = 0,
    phase_y: int = 0,
) -> np.ndarray:
    """Render a periodic DRAM word-line/bit-line/contact grid.

    Parameters
    ----------
    height, width : size of the canvas in pixels (1 pixel == 1 nm at the
        "100x" native resolution used throughout this project).
    pitch : spacing between neighbouring word lines / bit lines, in pixels.
        Real DRAM arrays are described in the public patent literature with
        pitches on the order of a few multiples of the minimum feature size
        F (e.g. word-line pitch ~2F, bit-line-contact pitch ~4F) — see
        research/citations.md, source [1]-[3]. We use a generic pixel pitch
        (default 70 px) that is illustrative rather than any specific,
        proprietary process node.
    line_width : stroke width of each word/bit line, in pixels.
    dot_radius : radius of the contact/via dot drawn at every intersection.
    line_intensity, dot_intensity, background : grayscale levels in [0, 1].
    phase_x, phase_y : pixel offset of the grid origin, used so the same
        generator can be reseeded/shifted (e.g. to emulate a die-to-die
        placement offset) without changing the pitch.

    Returns
    -------
    np.ndarray, shape (height, width), dtype float32, values in [0, 1].
    """
    if pitch <= 0:
        raise ValueError("pitch must be positive")

    canvas = np.full((height, width), background, dtype=np.float32)

    y_idx = (np.arange(height) - phase_y) % pitch
    x_idx = (np.arange(width) - phase_x) % pitch

    # Word lines: horizontal bands of thickness `line_width`, repeated every
    # `pitch` rows. Bit lines: same but vertical.
    word_line_rows = y_idx < line_width          # shape (H,)
    bit_line_cols = x_idx < line_width            # shape (W,)

    canvas[word_line_rows, :] = np.maximum(canvas[word_line_rows, :], line_intensity)
    canvas[:, bit_line_cols] = np.maximum(canvas[:, bit_line_cols], line_intensity)

    # Contact/via dots at every word-line x bit-line intersection. A dot can
    # only fall on rows/cols within `dot_radius` of a grid corner (mod
    # pitch), so we restrict the (expensive) distance computation to that
    # small subset of rows/cols instead of building a full (H, W) array —
    # this keeps generation fast even for large master canvases.
    row_near = np.minimum(y_idx, pitch - y_idx) <= dot_radius
    col_near = np.minimum(x_idx, pitch - x_idx) <= dot_radius
    row_ids = np.nonzero(row_near)[0]
    col_ids = np.nonzero(col_near)[0]
    if row_ids.size and col_ids.size:
        dy = np.minimum(y_idx[row_ids], pitch - y_idx[row_ids]).astype(np.float32)
        dx = np.minimum(x_idx[col_ids], pitch - x_idx[col_ids]).astype(np.float32)
        dist2 = dy[:, None] ** 2 + dx[None, :] ** 2
        local_mask = dist2 <= (dot_radius ** 2)
        sub = canvas[np.ix_(row_ids, col_ids)]
        sub[local_mask] = dot_intensity
        canvas[np.ix_(row_ids, col_ids)] = sub

    return np.clip(canvas, 0.0, 1.0)
