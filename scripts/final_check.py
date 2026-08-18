#!/usr/bin/env python3
"""Pre-submission repository sanity check."""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = [
    "README.md",
    "generate_dataset.py",
    "localize.py",
    "requirements.txt",
    "SUBMISSION_CHECKLIST.md",
    "dataset_generator/generate.py",
    "dataset_generator/layouts_dram.py",
    "dataset_generator/layouts_finfet.py",
    "dataset_generator/noise.py",
    "localization/localize.py",
    "localization/matching_classical.py",
    "evaluation/run_eval.py",
    "research/citations.md",
    "docs/methods_writeup.md",
]


def main() -> int:
    missing = [p for p in REQUIRED if not (ROOT / p).exists()]
    if missing:
        print("Missing required files:")
        for p in missing:
            print(f"  - {p}")
        return 1

    print("All required submission files are present.")
    print("Running automated tests...\n")
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q"],
        cwd=ROOT,
        check=False,
    )
    if result.returncode != 0:
        print("\nFAIL: tests did not pass.")
        return result.returncode

    print("\nPASS: repository structure and automated tests are healthy.")
    print("\nBefore final submission, also run:")
    print("  python -m pip freeze > requirements.txt")
    print("  python generate_dataset.py --style dram --num-pairs 1 --output-dir data/repro_test")
    print("  python localize.py <reference.png> <search.png>")
    print("  python -m evaluation.run_eval")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
