#!/usr/bin/env python3
"""Standalone Drift-Sense localization inference script.

This is the script intended for an evaluator to run on a reference/search
image pair. It accepts two image paths and prints the predicted center in
search-image pixel coordinates.

Usage:
    python localize.py path/to/reference.png path/to/search.png

Optional JSON output:
    python localize.py reference.png search.png --json
"""

from __future__ import annotations

import argparse
import json
import os
import sys

import cv2

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from localization.localize import localize as _localize


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Locate the reference pattern inside a 1000x1000 search image."
    )
    parser.add_argument("reference", help="Path to the 1000x1000 reference image.")
    parser.add_argument("search", help="Path to the 1000x1000 search image.")
    parser.add_argument(
        "--scale",
        type=float,
        default=10.0,
        help="Nominal zoom ratio. Default: 10.0.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON instead of a human-readable line.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    reference = cv2.imread(args.reference, cv2.IMREAD_GRAYSCALE)
    search = cv2.imread(args.search, cv2.IMREAD_GRAYSCALE)

    if reference is None:
        raise SystemExit(f"Could not read reference image: {args.reference}")
    if search is None:
        raise SystemExit(f"Could not read search image: {args.search}")

    if reference.shape != (1000, 1000):
        raise SystemExit(
            f"Reference image must be 1000x1000 grayscale; got {reference.shape}"
        )
    if search.shape != (1000, 1000):
        raise SystemExit(
            f"Search image must be 1000x1000 grayscale; got {search.shape}"
        )

    x, y, score = _localize(
        reference,
        search,
        expected_scale=args.scale,
    )

    if args.json:
        print(json.dumps({"x": float(x), "y": float(y), "score": float(score)}))
    else:
        print(f"Predicted center: x={x:.3f}, y={y:.3f}, score={score:.4f}")


if __name__ == "__main__":
    main()
