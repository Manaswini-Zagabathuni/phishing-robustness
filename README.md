# Phishing-URL Detector Robustness Evaluation

<<<<<<< HEAD
A course project to evaluate the **robustness of machine-learning phishing-URL
detectors**. The work is strictly **offline and defensive**: it studies how a
classifier's predictions change under small, string-level perturbations of a
URL, so that weaknesses can be understood and documented - not exploited.

> **Status:** The authorized dataset (PhiUSIIL, UCI #967, CC BY 4.0) has been
> **prepared** - ingestion, validation, label mapping, deduplication, and
> deterministic domain-disjoint splitting - into train/validation/test splits on
=======
An independent, defensive research prototype that evaluates the **robustness of
machine-learning phishing-URL detectors**. The work is strictly **offline and
defensive**: it studies how a classifier's predictions change under small,
string-level perturbations of a URL, so that weaknesses can be understood and
documented, not exploited.

> **Status:** The authorized dataset (PhiUSIIL, UCI #967, CC BY 4.0) has been
> **prepared**, ingestion, validation, label mapping, deduplication, and
> deterministic domain-disjoint splitting, into train/validation/test splits on
>>>>>>> 5f7cc3d (Update project documents and final report)
> a pinned Public Suffix List snapshot. Deterministic URL-string features, the
> **baseline classifiers** (logistic regression, random forest), and a
> deterministic **defensive URL-normalization** step are implemented, and **both
> the raw baseline and the normalization-defense models have been trained** on
> the prepared split; **clean-data results exist** (precision, recall, F1,
> ROC-AUC, false-positive rate, training time, prediction latency) and are
> written URL-free to the git-ignored `results/` tree. A **local-only prediction
> API** with Docker packaging is also implemented. The **offline robustness
> evaluator** is implemented (it only consumes a user-supplied clean-vs-variant
> benchmark; it never generates variants) but has **not been run**, because **no
<<<<<<< HEAD
> authorized benchmark is available** - so **robustness results are pending** and
> **no claim of adversarial robustness is made**; the clean-data results say
> nothing about behavior under perturbation. This project builds **no** URL
> evasion transformations. The data-prep core modules are covered by unit tests
> on synthetic fixtures. A written **final report** and an **oral-presentation
> outline** are **drafted** ([`docs/final-report.md`](docs/final-report.md),
> [`docs/presentation-outline.md`](docs/presentation-outline.md)) - not yet
> submitted or presented.
=======
> authorized benchmark is available**, so **robustness results are pending** and
> **no claim of adversarial robustness is made**; the clean-data results say
> nothing about behavior under perturbation. This project builds **no** URL
> evasion transformations. The data-prep core modules are covered by unit tests
> on synthetic fixtures. A written **final report**
> ([`docs/final-report.md`](docs/final-report.md)) and an **oral-presentation
> outline** ([`docs/presentation-outline.md`](docs/presentation-outline.md))
> accompany the project.
>>>>>>> 5f7cc3d (Update project documents and final report)

## Research goal

Measure how reliably an ML phishing-URL classifier holds its decision when a URL
string is perturbed in label-preserving ways (e.g. cosmetic rewrites that a
human would still read as the same link). The output is an empirical robustness
<<<<<<< HEAD
profile of **our own trained models on authorized datasets** - a defensive
=======
profile of **our own trained models on authorized datasets**, a defensive
>>>>>>> 5f7cc3d (Update project documents and final report)
diagnostic, not an attack toolkit.

## Scope and safety (non-negotiable)

This project treats every URL as an **inert string**. Specifically, the code and
the people running it will **never**:

- visit, fetch, resolve (DNS), ping, or otherwise contact any URL or host;
- render, download, or execute any website content, script, or payload;
- build tooling aimed at live sites or at evading a deployed/production service;
- use any dataset without authorization to use it.

All processing is pure string/feature manipulation on local files. See
[`docs/ethics-and-scope.md`](docs/ethics-and-scope.md) for the full statement.

## Project stages

All four stages below are implemented. Stage 3's empirical part is the one open
item: the robustness evaluator is built but has not been run, because no
authorized benchmark was supplied.

<<<<<<< HEAD
1. **Stage 1 - Data loading & URL-string features (scaffolded here).**
=======
1. **Stage 1, data loading and URL-string features (implemented, run).**
>>>>>>> 5f7cc3d (Update project documents and final report)
   Load an authorized, pre-collected dataset of labeled URL strings from local
   files; validate and split it deterministically; extract lexical/structural
   features from the URL string alone (length, token counts, character classes,
   parsed components via the Python standard library). No network use.
<<<<<<< HEAD
2. **Stage 2 - Baseline detector (planned, not built).**
   Train and evaluate a baseline classifier on the Stage 1 features; record
   standard metrics with fixed seeds.
3. **Stage 3 - Offline robustness perturbations (planned, not built).**
   Apply label-preserving, string-level transformations to held-out URLs and
   re-evaluate *our own* model offline to measure decision stability.
4. **Stage 4 - Metrics & reporting (planned, not built).**
   Aggregate robustness metrics and produce reproducible reports.
=======
2. **Stage 2, baseline detector (implemented, run).**
   Train and evaluate baseline classifiers (logistic regression, random forest)
   on the Stage 1 features; record standard clean-data metrics with fixed seeds.
3. **Stage 3, offline robustness evaluation (implemented, not run).**
   An evaluator consumes a user-supplied clean-vs-variant benchmark and measures
   the decision stability of *our own* models offline. It never generates
   variants. Not run: no authorized benchmark was supplied.
4. **Stage 4, metrics and reporting (implemented).**
   Reproducible clean-data metrics and the written report; robustness reporting
   is pending a benchmark.
>>>>>>> 5f7cc3d (Update project documents and final report)

## Repository layout

```
phishing-robustness/
├── README.md                 # this file
├── .gitignore                # excludes raw datasets, outputs, model artifacts
├── Dockerfile                # local demo API image (code + configs only)
├── .dockerignore             # keeps data/results/artifacts out of the image
├── requirements.txt          # PyYAML (CLI); numpy/pandas reserved for later
├── configs/
│   ├── stage1.yaml           # example Stage 1 run configuration
│   ├── data_prep.yaml        # data-preparation config (read by src.prepare)
│   ├── baseline.yaml         # baseline train/eval config, raw strings (src.train)
│   └── defense.yaml          # defense variant, normalization on (src.train)
├── data/
│   └── README.md             # dataset provenance, authorization, checksums
├── docs/
│   ├── ethics-and-scope.md   # offline/defensive guardrails
│   ├── stage2-data-plan.md   # data-preparation design & limitations
│   ├── baseline-plan.md      # baseline classifier design & defaults
│   ├── defense-normalization.md  # defensive URL normalization policy & limits
│   ├── robustness-eval.md    # robustness evaluator schema, metrics & limits
│   └── demo-api.md           # local-only prediction API + Docker usage
├── results/
│   └── README.md             # result-logging schema
├── src/
│   ├── __init__.py
│   ├── psl.py                # offline Public Suffix List + registered-domain
│   ├── load_data.py          # ingestion, validation, label mapping, dedup
│   ├── split.py              # deterministic domain-disjoint, balance-aware split
│   ├── config.py             # YAML config loading
│   ├── prepare.py            # CLI: python -m src.prepare --config ...
│   ├── features.py           # deterministic lexical/structural URL-string features
│   ├── normalize.py          # deterministic defensive URL-string canonicalizer
│   ├── baseline.py           # logistic-regression & random-forest factories
│   ├── train.py              # CLI: python -m src.train --splits-dir ... --config ...
│   ├── evaluate.py           # CLI: robustness eval vs a supplied benchmark
│   └── serve.py              # local-only prediction API (127.0.0.1)
└── tests/
    └── test_data_prep.py     # unit tests on synthetic fixtures (stdlib only)
```

Raw datasets (`data/*`, including the local PSL snapshot) and generated outputs
(`results/*`, including URL-bearing split manifests) are **git-ignored**;
documentation, schemas, config, and code are tracked.

## Data preparation (offline)

Runs entirely offline, it downloads nothing and makes no network, DNS, HTTP, or
browser request. Two **local** inputs are required and are git-ignored:

- the dataset CSV (an authorized dataset you place under `data/`), and
- a **Public Suffix List snapshot** at the path in `configs/data_prep.yaml`
  (`registered_domain.psl_snapshot_path`). If it is missing, the run fails
  clearly; the tool never fetches it.

```bash
python -m src.prepare --config configs/data_prep.yaml
```

### Expected input schema

A CSV with a header row and at least these two columns (names are configurable
in `data_prep.yaml` via `input.url_column` / `input.label_column`):

| column  | type   | description                                             |
|---------|--------|---------------------------------------------------------|
| `url`   | string | the URL as text (preserved verbatim; never fetched)     |
| `label` | string | the dataset's raw label; mapped to canonical `{0,1}` via `labels.mapping` |

The project's canonical labels are **`1 = phishing`, `0 = benign`**. An
**explicit, non-empty `labels.mapping` is required**, there is no assumed
default, and converts each source's raw values onto that convention. **Unmapped
label values are an error by default** (`labels.on_unmapped`, configurable to
`drop`).

### Outputs

On success the command writes, under `results/<run_id>/` (git-ignored):
a URL-free `summary.json` (counts, split sizes, target vs. achieved deviations,
quarantine counts, leakage-check results, dataset/config SHA-256); per-split
`train/validation/test.csv`; and, if any rows were quarantined, a
`quarantine.csv`. All per-split and quarantine files **contain URLs** and must
never be committed.

> This command has been run to produce the prepared splits, which are saved
> URL-free under the git-ignored `results/` tree; the unit tests exercise the
> logic on synthetic fixtures.

## Baseline training & evaluation (offline)

Trains and evaluates traditional baselines (logistic regression, random forest)
on the prepared splits. URL strings are read **only** to compute the
deterministic features in `src/features.py`; they are never written to any
report or model artifact. Offline throughout, no network, DNS, or website
access.

```bash
python -m src.train --splits-dir results/<run_id> --config configs/baseline.yaml
```

- **Baseline vs. defense:** the primary baseline (`configs/baseline.yaml`) uses
  **raw** URL strings (`normalization.enabled: false`). The **defense variant**
  (`configs/defense.yaml`) enables conservative, identity-preserving
  normalization (`src/normalize.py`) before featurization, pure string folding,
  never resolving or fetching. Run both on the **same** `--splits-dir` with the
  same seed/models to compare later, giving the defense run a separate
  `--output-dir` (e.g. `results/<run_id>/defense`, still git-ignored) so it does
  not overwrite the raw baseline's artifacts or `baseline_metrics.json`.
  Semantics-changing folds stay off; data
  prep/dedup keep the original strings; the summary records only *counts* of
  strings changed (no URLs). See [docs/defense-normalization.md](docs/defense-normalization.md).
- **Fits on the training split only**; validation and test are evaluated, not
  fitted.
- **Primary baseline defaults are fixed:** `class_weight` none for both models,
  decision **threshold 0.5**, and the current feature set / `FEATURE_VERSION`
  (no PSL-derived features). `class_weight=balanced` is only a possible later
  comparison. **Model and threshold choices must never be selected using test
  results**, selection uses validation; test is for final reporting only.
- Reports, per model, on validation and test: **precision, recall, F1, ROC-AUC,
  false-positive rate**, plus **training time** and **per-sample prediction
  latency**.
- Writes under `results/<run_id>/` (git-ignored): a **URL-free**
  `baseline_metrics.json` and fitted model artifacts in `models/`. No raw URLs
  appear in any output.

> Trained: the baseline (raw) and defense (normalized) models were fit on the
> prepared splits, and clean-data metrics are saved URL-free under the
> git-ignored `results/` tree.

## Robustness evaluation (offline)

Evaluates locally-trained models against a **user-supplied** benchmark that
pairs each clean URL with its variant(s). It **only consumes** supplied variants
(it never generates, optimizes, or searches for them) and treats URLs as inert
strings (no network).

```bash
python -m src.evaluate --benchmark <benchmark.csv> \
  --models-dir results/<run_id>/models --config configs/baseline.yaml
```

- Pass the **same config the models were trained with** so the input pipeline
  (features + normalization) matches.
- Reports, per model: precision / recall / F1 / FPR on the clean and variant
  sets, their **change**, and **prediction consistency** (class-match rate +
  flip counts) between clean and variants.
- Writes a **URL-free** `robustness_eval.json` under `results/` (git-ignored),
  no URLs or sample IDs. See [docs/robustness-eval.md](docs/robustness-eval.md).

> **No robustness results available.** The evaluator is implemented, and its
> upstream inputs now exist, the baseline and defense models are trained on the
> prepared split (`results/<run_id>/`) with a pinned PSL snapshot. But **no
> authorized robustness benchmark has been supplied** (`data/robustness_benchmark.csv`
> is absent), so the evaluator has **not** been run and **no robustness metrics
> exist**. The clean-data training metrics are **not** evidence of robustness to
> perturbation; no adversarial-robustness claim is made. Supply a local,
> authorized benchmark (schema in [docs/robustness-eval.md](docs/robustness-eval.md))
> to produce results.

## Local demo API (offline)

A minimal **local-only** HTTP server that returns a loaded model's prediction +
phishing score for a submitted URL string. The URL is an **inert string** (never
resolved/fetched/visited) and is **never logged or persisted**; the server makes
no network request and **always binds 127.0.0.1** (loopback only, no host
override; one model per process). The model artifact is
loaded from a **user-supplied read-only path**, if it's missing the server
**fails clearly** instead of returning placeholder predictions.

```bash
python -m src.serve --model /abs/path/to/model.joblib --config configs/baseline.yaml
curl -s http://127.0.0.1:8000/predict -H 'Content-Type: application/json' \
  -d '{"url": "http://example.invalid/login"}'
```

Docker (image holds code + configs only; artifact mounted read-only, port
published to loopback only):

```bash
docker build -t phishing-robustness-demo .
docker run --rm -p 127.0.0.1:8000:8000 \
  -v /abs/path/model.joblib:/model/model.joblib:ro \
  -e MODEL_PATH=/model/model.joblib phishing-robustness-demo
```

See [docs/demo-api.md](docs/demo-api.md). No model artifact is bundled in Git or
the image, so supply a local artifact path to serve.

## Setup

To run the pipeline locally:

```bash
cd phishing-robustness
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## How results will be recorded

Every run writes a row to a results log under `results/` using the fixed schema
in [`results/README.md`](results/README.md): a unique run id, UTC timestamp,
stage, dataset name + checksum, config hash, random seed, metric name, and
metric value. Results are written by code only, never edited by hand, so that
runs are reproducible and no number is invented. Generated result files are
written under the git-ignored `results/` tree and are not committed; only
`results/README.md` is tracked.
