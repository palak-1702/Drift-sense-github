#!/usr/bin/env python3
"""Standalone synthetic dataset generator for Drift-Sense.

Usage:
    python generate_dataset.py --style dram --num-pairs 10 --output-dir data/demo
    python generate_dataset.py --style finfet --num-pairs 10 --output-dir data/demo
    python generate_dataset.py --style both --num-pairs 20 --output-dir data/demo

Each pair contains:
    reference/<id>_reference.png
    search/<id>_search.png

Ground truth is written to:
    ground_truth.csv
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
import time

# Make the script runnable from the repository root without requiring
# installation as a package.
ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from dataset_generator.generate import generate_pair, save_pair


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate synthetic DRAM/FinFET reference-search image pairs."
    )
    parser.add_argument(
        "--style",
        choices=("dram", "finfet", "both"),
        required=True,
        help="Semiconductor architecture to generate, or 'both' for an alternating mix.",
    )
    parser.add_argument(
        "--num-pairs",
        type=int,
        required=True,
        help="Number of image pairs to generate.",
    )
    parser.add_argument(
        "--output-dir",
        required=True,
        help="Directory where reference/, search/, and ground_truth.csv are written.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=1000,
        help="Starting random seed. Each pair uses seed + index. Default: 1000.",
    )
    parser.add_argument(
        "--edge-case",
        choices=("none", "near_border", "high_noise"),
        default="none",
        help="Optional harder generation mode applied to every pair.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.num_pairs <= 0:
        raise SystemExit("--num-pairs must be greater than 0")

    ref_dir = os.path.join(args.output_dir, "reference")
    search_dir = os.path.join(args.output_dir, "search")
    os.makedirs(ref_dir, exist_ok=True)
    os.makedirs(search_dir, exist_ok=True)

    labels_path = os.path.join(args.output_dir, "ground_truth.csv")
    started = time.perf_counter()

    with open(labels_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "id",
                "style",
                "seed",
                "reference_path",
                "search_path",
                "center_x",
                "center_y",
            ]
        )

        for i in range(args.num_pairs):
            seed = args.seed + i
            if args.style == "both":
                style = "dram" if i % 2 == 0 else "finfet"
            else:
                style = args.style

            edge_case = None if args.edge_case == "none" else args.edge_case
            reference, search, gt = generate_pair(
                seed=seed,
                style=style,
                edge_case=edge_case,
            )

            sample_id = f"pair_{i + 1:05d}"
            ref_path, search_path = save_pair(
                reference,
                search,
                args.output_dir,
                sample_id,
            )

            # Move files into the requested reference/ and search/ subfolders.
            final_ref = os.path.join(ref_dir, os.path.basename(ref_path))
            final_search = os.path.join(search_dir, os.path.basename(search_path))
            os.replace(ref_path, final_ref)
            os.replace(search_path, final_search)

            writer.writerow(
                [
                    sample_id,
                    style,
                    seed,
                    os.path.relpath(final_ref, args.output_dir),
                    os.path.relpath(final_search, args.output_dir),
                    f"{gt[0]:.6f}",
                    f"{gt[1]:.6f}",
                ]
            )

            print(
                f"[{i + 1:>5}/{args.num_pairs}] seed={seed} style={style:<6} "
                f"gt=({gt[0]:.2f}, {gt[1]:.2f})"
            )

    elapsed = time.perf_counter() - started
    print("\nDataset generation complete.")
    print(f"Pairs      : {args.num_pairs}")
    print(f"Output     : {os.path.abspath(args.output_dir)}")
    print(f"Ground truth: {os.path.abspath(labels_path)}")
    print(f"Elapsed    : {elapsed:.2f} s")


if __name__ == "__main__":
    main()
