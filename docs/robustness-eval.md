# Robustness-Evaluation Stage

**Status: implemented; no robustness results available.** The evaluator is
implemented and its upstream inputs now exist — the dataset is prepared into
domain-disjoint splits and the baseline and defense models are trained
(`results/<run_id>/`) on a pinned PSL snapshot. However, **no authorized
robustness benchmark has been supplied** (`data/robustness_benchmark.csv` is
absent), so the evaluator has **not** been run and **no robustness metrics exist
or are claimed**. Clean-data training metrics are **not** evidence of robustness
to perturbation, and no adversarial-robustness claim is made here. This
corresponds to the root README roadmap's **Stage 4 — metrics & reporting**
applied to robustness.

## What it does

`src/evaluate.py` loads existing locally-trained `.joblib` models and a
**user-supplied** benchmark that pairs each clean URL with its variant(s). It
applies the same feature extraction and the training config's normalization
policy, then reports aggregate metrics comparing clean vs. variant inputs.

> **It never generates, optimizes, or searches for URL variants.** Variants are
> read from the benchmark file only. This stage builds no URL transformations.

## Offline / defensive contract

- URLs are inert strings; no DNS, HTTP, browser, or website request is made.
- Only **URL-free aggregate** summaries are written, under the git-ignored
  results dir. No URLs and no sample IDs are written out.

## Command

```bash
python -m src.evaluate \
  --benchmark <benchmark.csv> \
  --models-dir results/<run_id>/models \
  --config configs/baseline.yaml \
  [--out results/<run_id>]
```

Pass the **same config the models were trained with** (`baseline.yaml` for the
raw baseline, `defense.yaml` for the normalized defense) so the evaluator's
input pipeline matches the model's.

## Input schema (long format, one URL per row)

| column      | required | description                                               |
|-------------|----------|-----------------------------------------------------------|
| `sample_id` | yes      | groups a clean URL with its variant(s)                    |
| `role`      | yes      | `clean` or `variant`                                      |
| `url`       | yes      | the URL string (inert; never fetched)                     |
| `label`     | optional | canonical `1 = phishing`, `0 = benign`                    |

Rules:
- Exactly **one `clean`** row per `sample_id`; zero or more `variant` rows.
- A variant with no `label` **inherits its clean sample's label** (the supplier
  asserts variants are label-preserving; this tool does not verify that).
- Classification metrics are reported only for a set whose rows all have labels;
  **prediction consistency needs no labels.**
- Column names can be overridden via `evaluation.columns` in the config.

## Metrics (per model, aggregate)

- **Clean** and **variant** sets: precision, recall, F1, ROC-AUC (if both
  classes present), and false-positive rate, each with its confusion counts.
- **Performance change:** variant-minus-clean deltas for precision, recall, F1,
  and false-positive rate.
- **Prediction consistency:** over (clean, variant) pairs, the fraction whose
  predicted class matches, plus flip counts — `flip_to_phishing` (clean benign →
  variant phishing) and `flip_to_benign` (clean phishing → variant benign).
- **Score drift:** over the same pairs, the **mean absolute** and **mean signed**
  change in the phishing-class score (variant minus its clean sample). Aggregated
  **by model only**; no per-sample values, URLs, or sample IDs are written.
- **Normalization effect:** URL-free counts of how many clean/variant strings
  changed under normalization and how many were invalid IDNs.

### Modes

- **label_based** (labels present): all of the above, including the clean/variant
  classification metrics and their change.
- **consistency_only** (labels absent): prediction consistency and score drift
  are reported; **label-based metrics are marked unavailable**
  (`label_based_metrics_status: unavailable_no_labels`, clean/variant/
  performance_change are `null`).

> **Score changes are model outputs, not ground truth.** A score or class change
> between a clean URL and a variant reflects how *this model* responds to the
> string; it is **not** evidence that the variant preserves (or fails to
> preserve) the original URL's real-world behavior.

## Limitations

- Measures the supplied benchmark only; coverage and difficulty are entirely the
  benchmark's. Results **do not** bound robustness to variants not in the file.
- Label-preserving-ness of variants is **assumed** from the supplier, not
  checked.
- Consistency compares predicted classes at the fixed threshold; sub-threshold
  movement that doesn't flip the class is captured instead by the score-drift
  metrics (mean absolute / mean signed phishing-score change).
- Applying the model's normalization policy is part of the model's input
  pipeline, not variant generation; a raw-baseline config applies none.
- No statistical significance or confidence intervals are computed.

## Remaining decisions

- **Benchmark provenance/authorization** — the one remaining blocker: a local,
  authorized clean-vs-variant benchmark at `data/robustness_benchmark.csv` must
  be supplied before any robustness result can be produced. The dataset splits,
  trained baseline/defense models, and pinned PSL snapshot are all resolved.

Settled: score-level drift (mean absolute and mean signed phishing-score change)
is reported alongside class-flip consistency; when labels are absent the
evaluator degrades to consistency-only (consistency + score drift) rather than
failing.
