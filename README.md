# Drift-Sense — Semiconductor Navigation Error Recovery

Applied Materials hackathon submission for the **Drift-Sense** problem.

## 1. What this repository does

The system solves a search-and-localize problem:

- **Reference image:** 1000×1000 grayscale image captured at 100× magnification.
- **Search image:** 1000×1000 grayscale image captured at 10× magnification.
- The same physical pattern appears in the search image at approximately **10× smaller scale**.
- The inference system returns the center `(x, y)` of the matching region in search-image pixels.

The official problem also requires participants to generate their own synthetic image pairs because no proprietary dataset is provided.

## 2. Repository structure

```text
Drift-Sense/
├── generate_dataset.py          # Required standalone dataset-generator CLI
├── localize.py                  # Required standalone inference CLI
├── dataset_generator/           # DRAM/FinFET layout + SEM noise generation
├── localization/                # Classical multi-scale NCC implementation
├── evaluation/                  # 30-case benchmark and failure analysis
├── research/                    # Literature and augmentation justification
├── docs/                        # Detailed methodology and setup documentation
├── tests/                       # Automated regression tests
├── training/                    # N/A for this classical-only submission
├── presentation/               # Presentation assets/notes
├── requirements.txt             # Development dependencies
└── SUBMISSION_CHECKLIST.md      # Final packaging checklist
```

## 3. Environment setup

Recommended: Python 3.10+.

### Windows PowerShell

```powershell
cd path\to\Drift-Sense
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Verify:

```powershell
python --version
python -m pytest -q
```

Expected test result for the current repository: **8 passed**.

> Before final submission, run `python -m pip freeze > requirements.txt` inside the exact development environment used for the final benchmark, as required by the hackathon. Commit that resulting file.

## 4. Generate a sample pair

### DRAM

```powershell
python generate_dataset.py --style dram --num-pairs 1 --output-dir data/demo_dram
```

### FinFET

```powershell
python generate_dataset.py --style finfet --num-pairs 1 --output-dir data/demo_finfet
```

### Mixed dataset

```powershell
python generate_dataset.py --style both --num-pairs 20 --output-dir data/demo_both
```

The generator creates:

```text
data/demo_both/
├── reference/
│   ├── pair_00001_reference.png
│   └── ...
├── search/
│   ├── pair_00001_search.png
│   └── ...
└── ground_truth.csv
```

`ground_truth.csv` records the true center `(x, y)` for every pair.

## 5. Run localization on a pair

```powershell
python localize.py data/demo_both/reference/pair_00001_reference.png data/demo_both/search/pair_00001_search.png
```

Example output:

```text
Predicted center: x=503.200, y=412.700, score=0.94xx
```

For machine-readable output:

```powershell
python localize.py data/demo_both/reference/pair_00001_reference.png data/demo_both/search/pair_00001_search.png --json
```

Output format:

```json
{"x": 503.2, "y": 412.7, "score": 0.94}
```

## 6. Run the benchmark

```powershell
python -m evaluation.run_eval
```

The benchmark runs 30 randomized cases and reports:

- localization error in search-image pixels;
- percentage within the stated tolerance;
- runtime per 1000×1000 image pair;
- an honest periodicity failure case.

The repository contains a committed benchmark summary under `evaluation/results/`.
The latest team run is also recorded in `evaluation/results/latest_console_run.md`.
These are results on our **synthetic benchmark**, not a claim about the organizer's hidden test set.

## 7. Method summary

The current submission uses a classical computer-vision approach:

```text
Reference image
      │
      ▼
Resize around known 10× scale
      │
      ▼
Light denoising
      │
      ▼
Normalized cross-correlation
      │
      ▼
Multiple candidate peaks
      │
      ▼
Periodicity-aware candidate selection
      │
      ▼
Predicted (x, y)
```

Deep learning is not used in the current submission because the classical baseline is already operational and the hackathon does not require a DL method.

## 8. Synthetic data methodology

The generator first creates a continuous high-resolution master layout and derives the reference and search views from it. This preserves the required physical relationship instead of pasting an unrelated reference image into a search image.

Two architecture families are supported:

- DRAM-style periodic word-line/bit-line/contact arrays.
- FinFET-style parallel fins crossed by gate structures.

Independent Poisson/Gaussian SEM noise and edge-brightening effects are applied separately to the reference and search captures. The search capture is intentionally noisier.

See:

- `research/citations.md`
- `research/dram_finfet_structure_notes.md`
- `research/sem_noise_notes.md`
- `docs/methods_writeup.md`

## 9. Reproducibility

All synthetic generation is seed-controlled. Ground-truth coordinates are generated automatically from the crop coordinates in the master layout.

Run tests before submission:

```powershell
python -m pytest -q
```

Then run a fresh benchmark:

```powershell
python -m evaluation.run_eval
```

Do not manually edit evaluation results to improve reported accuracy.

## 10. Submission requirements

The final ZIP should contain:

- `README.md`
- `generate_dataset.py`
- `localize.py`
- complete source folders
- `requirements.txt` produced with `pip freeze` from the final environment
- citation/supporting-reference document
- evaluation results and honest failure case
- training/model files only if a DL model is actually used.

See `SUBMISSION_CHECKLIST.md` before creating the final ZIP.
