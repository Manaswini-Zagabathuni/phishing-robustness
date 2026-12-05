# Phishing-URL Detector Robustness Evaluation

A course project to evaluate the **robustness of machine-learning phishing-URL
detectors**. The work is strictly **offline and defensive**: it studies how a
classifier's predictions change under small, string-level perturbations of a
URL, so that weaknesses can be understood and documented — not exploited.

> **Status:** Stage 1 scaffolding only. No models, feature extractors, or
> perturbations are implemented yet. Code files are stubs that raise
> `NotImplementedError`. No experiments have been run and no results exist.

## Research goal

Measure how reliably an ML phishing-URL classifier holds its decision when a URL
string is perturbed in label-preserving ways (e.g. cosmetic rewrites that a
human would still read as the same link). The output is an empirical robustness
profile of **our own trained models on authorized datasets** — a defensive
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

## Planned stages

Only **Stage 1** is scaffolded in this repository. Later stages are described so
the plan is visible, but their directories and code are intentionally absent
until approved.

1. **Stage 1 — Data loading & URL-string features (scaffolded here).**
   Load an authorized, pre-collected dataset of labeled URL strings from local
   files; validate and split it deterministically; extract lexical/structural
   features from the URL string alone (length, token counts, character classes,
   parsed components via the Python standard library). No network use.
2. **Stage 2 — Baseline detector (planned, not built).**
   Train and evaluate a baseline classifier on the Stage 1 features; record
   standard metrics with fixed seeds.
3. **Stage 3 — Offline robustness perturbations (planned, not built).**
   Apply label-preserving, string-level transformations to held-out URLs and
   re-evaluate *our own* model offline to measure decision stability.
4. **Stage 4 — Metrics & reporting (planned, not built).**
   Aggregate robustness metrics and produce reproducible reports.

## Repository layout

```
phishing-robustness/
├── README.md                 # this file
├── .gitignore                # excludes raw datasets and generated outputs
├── requirements.txt          # planned Stage 1 dependencies (not yet installed)
├── configs/
│   └── stage1.yaml           # example Stage 1 run configuration
├── data/
│   └── README.md             # dataset provenance, authorization, checksums
├── docs/
│   └── ethics-and-scope.md   # offline/defensive guardrails
├── results/
│   └── README.md             # result-logging schema
└── src/
    ├── __init__.py
    ├── load_data.py          # Stage 1 stub: load/validate/split local data
    └── features.py           # Stage 1 stub: URL-string feature extraction
```

Raw datasets (`data/*`) and generated outputs (`results/*`) are **git-ignored**;
documentation, schemas, and code are tracked.

## Setup (planned — not yet executed)

These steps are documented for later; nothing here has been installed or run.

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
metric value. Results are written by code only — never edited by hand — so that
runs are reproducible and no number is invented. Until an experiment is actually
run, `results/` stays empty.
