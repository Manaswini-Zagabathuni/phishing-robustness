"""CLI: train & evaluate baseline classifiers on prepared splits (offline).

    python -m src.train --splits-dir results/<run_id> --config configs/baseline.yaml

By default, model artifacts and the metrics JSON are written back into
``--splits-dir``. Pass ``--output-dir`` to write them elsewhere (it must be a
git-ignored location, e.g. a subdirectory of the run dir) so that two configs —
for instance the raw baseline and the normalization defense — can be trained on
the SAME split without overwriting each other's artifacts or metrics:

    python -m src.train --splits-dir results/<run_id> --config configs/defense.yaml \
        --output-dir results/<run_id>/defense

It reads the prepared train/validation/test manifests produced by src.prepare,
turns each URL *string* into the deterministic feature vector from features.py,
**fits only on the training split**, and evaluates clean-data metrics on
validation and test: precision, recall, F1, ROC-AUC, false-positive rate, plus
training time and per-sample prediction latency.

Outputs (written under the git-ignored results dir): a **URL-free** metrics JSON
and fitted model artifacts. Raw URLs are read only to compute features in
memory; they are NEVER written to any report or artifact.

Nothing is downloaded and no network request is made. This has NOT been run: the
dataset, authorization, label mapping, and PSL snapshot are unresolved, so no
prepared splits exist yet and no results are produced or claimed.
"""

from __future__ import annotations

import argparse
import csv
import datetime as _dt
import json
import os
import sys
import time

from . import baseline
from . import config as _config
from . import features
from . import normalize as _normalize


def _utc_now_iso() -> str:
    return _dt.datetime.now(_dt.timezone.utc).isoformat()


def load_split(path: str, url_column: str, label_column: str,
               norm_policy=None, apply_normalization=True):
    """Load a split manifest. Returns (feature_matrix, labels, norm_stats).

    When normalization is enabled, each URL string is defensively normalized
    before featurization. The ORIGINAL string is kept in memory only long enough
    to compare against the normalized form (to count how many rows changed); no
    URL — original or normalized — is retained or written anywhere.
    """
    X, y = [], []
    n = changed = invalid_idn = 0
    with open(path, "r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        if url_column not in (reader.fieldnames or []) or label_column not in (reader.fieldnames or []):
            raise ValueError(
                f"{path}: expected columns {url_column!r} and {label_column!r}, "
                f"got {reader.fieldnames!r}"
            )
        for row in reader:
            original = row[url_column]              # kept only in this iteration
            if apply_normalization:
                res = _normalize.normalize_url(original, norm_policy)
                url_for_features = res.normalized
                n += 1
                changed += 1 if res.changed else 0
                invalid_idn += 1 if res.invalid_idn else 0
            else:
                url_for_features = original
                n += 1
            X.append(features.vectorize(url_for_features))  # featurize; URL not retained
            y.append(int(row[label_column]))
    norm_stats = {"n": n, "normalized_changed": changed,
                  "invalid_idn": invalid_idn, "applied": apply_normalization}
    return X, y, norm_stats


def _confusion(y_true, y_pred):
    tp = fp = tn = fn = 0
    for t, p in zip(y_true, y_pred):
        if p == 1 and t == 1:
            tp += 1
        elif p == 1 and t == 0:
            fp += 1
        elif p == 0 and t == 0:
            tn += 1
        else:
            fn += 1
    return tp, fp, tn, fn


def evaluate(model, X, y, threshold: float) -> dict:
    """Clean-data metrics on (X, y). Measures prediction latency on this set."""
    from sklearn.metrics import precision_score, recall_score, f1_score, roc_auc_score

    t0 = time.perf_counter()
    scores = baseline.predict_scores(model, X)
    latency_total = time.perf_counter() - t0
    y_pred = [1 if s >= threshold else 0 for s in scores]
    tp, fp, tn, fn = _confusion(y, y_pred)

    # ROC-AUC needs both classes present.
    try:
        roc_auc = float(roc_auc_score(y, scores)) if len(set(y)) > 1 else None
    except ValueError:
        roc_auc = None

    n = len(y) or 1
    return {
        "n": len(y),
        "threshold": threshold,
        "precision": float(precision_score(y, y_pred, zero_division=0)),
        "recall": float(recall_score(y, y_pred, zero_division=0)),
        "f1": float(f1_score(y, y_pred, zero_division=0)),
        "roc_auc": roc_auc,
        "false_positive_rate": (fp / (fp + tn)) if (fp + tn) else 0.0,
        "confusion": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
        "predict_latency_ms_per_sample": (latency_total / n) * 1000.0,
        "predict_latency_total_s": latency_total,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m src.train",
        description="Offline training/evaluation of baseline URL-string classifiers.",
    )
    parser.add_argument("--splits-dir", required=True,
                        help="directory with train.csv / validation.csv / test.csv")
    parser.add_argument("--config", required=True, help="path to baseline.yaml")
    parser.add_argument("--output-dir", default=None,
                        help="where to write model artifacts and metrics "
                             "(default: --splits-dir). Use a separate, "
                             "git-ignored dir to compare configs (e.g. baseline "
                             "vs defense) on the same split without overwriting.")
    args = parser.parse_args(argv)

    cfg = _config.load_config(args.config)
    seed = cfg.get("seed", 42)
    threshold = cfg.get("threshold", 0.5)
    models = cfg.get("models", ["logistic_regression", "random_forest"])
    model_params = cfg.get("model_params", {})
    url_column = cfg.get("url_column", "url")
    label_column = cfg.get("label_column", "label")

    norm_cfg = cfg.get("normalization", {}) or {}
    apply_norm = norm_cfg.get("enabled", True)
    norm_policy = norm_cfg.get("policy", {}) or {}
    effective_policy = dict(_normalize.DEFAULT_POLICY)
    effective_policy.update(norm_policy)

    paths = {s: os.path.join(args.splits_dir, f"{s}.csv")
             for s in ("train", "validation", "test")}
    for s, p in paths.items():
        if not os.path.isfile(p):
            print(f"ERROR: missing {s} split at {p!r}. Run src.prepare first; "
                  f"nothing is downloaded.", file=sys.stderr)
            return 2

    Xtr, ytr, norm_tr = load_split(paths["train"], url_column, label_column,
                                   norm_policy, apply_norm)
    Xva, yva, norm_va = load_split(paths["validation"], url_column, label_column,
                                   norm_policy, apply_norm)
    Xte, yte, norm_te = load_split(paths["test"], url_column, label_column,
                                   norm_policy, apply_norm)

    out_dir = args.output_dir if args.output_dir else args.splits_dir
    models_dir = os.path.join(out_dir, "models")
    os.makedirs(models_dir, exist_ok=True)

    import joblib  # part of scikit-learn's deps

    results = {
        "timestamp_utc": _utc_now_iso(),
        "stage": "baseline",
        "seed": seed,
        "threshold": threshold,
        "feature_version": features.FEATURE_VERSION,
        "feature_names": features.FEATURE_NAMES,
        "config_sha256": _config.file_sha256(args.config),
        "n_train": len(ytr), "n_validation": len(yva), "n_test": len(yte),
        "normalization": {
            "enabled": apply_norm,
            "effective_policy": effective_policy,
            # URL-free: counts only, how many strings changed under normalization
            "train": norm_tr, "validation": norm_va, "test": norm_te,
        },
        "models": {},
    }

    for name in models:
        model = baseline.build_model(name, seed=seed, params=model_params.get(name, {}))
        t0 = time.perf_counter()
        model.fit(Xtr, ytr)                     # FIT ON TRAINING DATA ONLY
        train_time = time.perf_counter() - t0
        results["models"][name] = {
            "training_time_s": train_time,
            "validation": evaluate(model, Xva, yva, threshold),
            "test": evaluate(model, Xte, yte, threshold),
        }
        joblib.dump(model, os.path.join(models_dir, f"{name}.joblib"))

    # URL-free metrics summary (no raw URLs are included anywhere).
    with open(os.path.join(out_dir, "baseline_metrics.json"), "w", encoding="utf-8") as fh:
        json.dump(results, fh, indent=2, sort_keys=True)

    print(json.dumps(results, indent=2, sort_keys=True))
    print(f"\nWrote metrics + model artifacts under {out_dir} (git-ignored; URL-free).",
          file=sys.stderr)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
