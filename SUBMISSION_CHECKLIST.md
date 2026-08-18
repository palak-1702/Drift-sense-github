# Drift-Sense Final Submission Checklist

Use this checklist immediately before creating the ZIP for Applied Materials.

## Required deliverables

- [ ] `README.md` explains setup, sample generation, inference, evaluation, and repository structure.
- [ ] `generate_dataset.py` is a standalone `.py` script.
- [ ] Dataset generator accepts architecture style, number of pairs, and output directory.
- [ ] Dataset generator records ground-truth `(x, y)` coordinates for every pair.
- [ ] `localize.py` is a standalone `.py` inference script.
- [ ] Inference accepts a reference-image path and search-image path without manual code edits.
- [ ] Inference prints the predicted center `(x, y)`.
- [ ] If a DL model is used, model weights are included and loaded automatically.
- [ ] If a DL model is used, training script/notebook is included.
- [ ] If no DL model is used, `training/README.md` explicitly states that the DL deliverable is not applicable.
- [ ] `requirements.txt` is generated with `python -m pip freeze` from the exact final development environment.
- [ ] `research/citations.md` contains all references used to justify structure, noise, and augmentation choices.
- [ ] Citations in the final presentation match the citation document.

## Validation

- [ ] `python -m pytest -q` passes.
- [ ] A clean environment can install `requirements.txt`.
- [ ] `python generate_dataset.py --style dram --num-pairs 1 --output-dir data/repro_test` works.
- [ ] `python localize.py <reference> <search>` works without source-code edits.
- [ ] `python -m evaluation.run_eval` completes successfully.
- [ ] The reported 30-case result is generated from a fresh run.
- [ ] Evaluation tolerance is explicitly stated in the report.
- [ ] Runtime is measured only for the inference/localization stage and is described accurately.
- [ ] At least one honest failure case is preserved and explained.
- [ ] No result is presented as performance on Applied Materials' hidden test set.

## Repository hygiene

- [ ] Remove `.venv/`, `__pycache__/`, `.pytest_cache/`, and other local build/cache folders.
- [ ] Remove unnecessary large generated datasets unless explicitly required.
- [ ] Keep only a small sample pair for demonstration.
- [ ] Confirm all source files are committed.
- [ ] Confirm no absolute Windows paths are hard-coded.
- [ ] Confirm no API keys, credentials, or personal information are committed.
- [ ] Clone the repository into a fresh folder and test it from there.

## Final ZIP

- [ ] ZIP the repository root, not an unrelated parent folder.
- [ ] Open the ZIP and verify `README.md` is visible immediately inside the project folder.
- [ ] Verify the evaluator can find `generate_dataset.py` and `localize.py` immediately.
- [ ] Verify `requirements.txt` is present.
- [ ] Verify citations and evaluation results are present.
