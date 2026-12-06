# Baseline Classifier Stage (design + implementation notes)

**Status: implemented and run.** The authorized dataset (PhiUSIIL, UCI #967) is
prepared into domain-disjoint splits on a pinned PSL snapshot, and both baseline
models are trained; clean-data metrics are saved URL-free under the git-ignored
results/ tree. No robustness results are claimed (the robustness evaluator was
not run, because no authorized benchmark was supplied). This corresponds to the
root README roadmap's **Stage 2 (baseline detector)**.

## Offline / defensive guarantees

- URL **strings** are read only to compute features in memory; they are never
  fetched, resolved, rendered, or executed, and no network request is made.
- Raw URLs are **never written** to any metrics report or model artifact.
- Everything operates on the local prepared splits from `src.prepare`.

## Features (`src/features.py`)

A deterministic, fixed-order (`FEATURE_NAMES`, versioned by `FEATURE_VERSION`)
vector of lexical/structural properties of the URL string: lengths (URL, host,
path, query, fragment), character counts and ratios (dots, hyphens, digits,
special characters, percent-encodings), host structure (label count, TLD label
length, IP-literal flag, punycode-label flag, port flag), and token statistics.
All are pure functions of the string, using only `urllib.parse` and the PSL
module's string-only `is_ip_literal`.

## Models (`src/baseline.py`)

- **logistic_regression**, `StandardScaler` + `LogisticRegression` (scaling
  matters given the feature magnitude ranges).
- **random_forest**, `RandomForestClassifier` with `n_jobs=1`.

Both take a fixed `random_state` (seed) for determinism. For the **primary
baseline, `class_weight` is none** for both models. `class_weight=balanced` is a
**possible later comparison only**, not part of the primary baseline; if run,
it is reported as a separate, clearly labeled variant.

## Training / evaluation (`src/train.py`)

- Loads `train/validation/test.csv` from a prepared `--splits-dir`.
- **Fits on training data only.** Validation and test are evaluated, never fit.
- Reports clean-data **precision, recall, F1, ROC-AUC, false-positive rate**,
  plus **training time** and **per-sample prediction latency**, for each model
  on validation and test.
- **Selection discipline:** model and threshold choices are **fixed** and must
  **not** be selected or tuned using the **test** split. Any model selection or
  tuning uses the **validation** split; the test split is for final reporting
  only. The fixed defaults are `class_weight` none and **threshold 0.5**.
- Writes a **URL-free** `baseline_metrics.json` (metrics, feature version +
  names, seed, threshold, split sizes, config SHA-256) and fitted model
  artifacts under the git-ignored results dir.

## Settled defaults (primary baseline)

- **class_weight: none** for both logistic regression and random forest.
- **threshold: 0.5**, fixed.
- **Feature set and `FEATURE_VERSION` unchanged**; **no PSL-derived features**
  (so feature extraction needs no PSL snapshot).
- `class_weight=balanced` is kept as a **possible later comparison only**, not
  part of the primary baseline.
- **No model choice or threshold may be selected using test results**, use
  validation for any selection; test is final-reporting only.

## Upstream inputs (settled)

- Dataset (PhiUSIIL, UCI #967), authorization, label mapping, and the pinned PSL
  snapshot are all settled; see `../data/README.md` and `configs/data_prep.yaml`.
