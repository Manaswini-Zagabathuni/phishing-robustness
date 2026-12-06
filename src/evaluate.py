"""CLI: offline robustness evaluation of locally trained models against a
USER-SUPPLIED benchmark of clean URL strings and their variants.

    python -m src.evaluate \
        --benchmark <benchmark.csv> \
        --models-dir results/<run_id>/models \
        --config configs/baseline.yaml \
        [--out results/<run_id>]

It loads existing locally-trained `.joblib` model artifacts, applies the SAME
feature extraction and the config's normalization policy used at training, and
compares each clean input with the supplied variant(s) of the same sample. It
reports aggregate precision / recall / F1 / false-positive-rate on the clean and
variant sets, the change between them, prediction consistency, and score drift
(mean absolute and mean signed change in the phishing-class score) between clean
and variants. When labels are absent it runs in consistency-only mode: label-
based metrics are marked unavailable while consistency and score drift still
report. Score changes are model outputs, not proof that a variant preserves the
original URL's behavior.

IMPORTANT, this tool only CONSUMES variants that are already in the benchmark
file. It NEVER generates, optimizes, or searches for URL variants.

Offline/defensive contract: URLs are inert strings. No DNS, HTTP, browser, or
website request is ever made. Only URL-free aggregate summaries are written,
under the git-ignored results dir (no URLs or sample IDs are written out).

NOT run: no authorized clean-vs-variant benchmark has been supplied, so the
evaluator has not been executed and no robustness results are produced or
claimed. The trained model artifacts and pinned PSL snapshot already exist; only
the benchmark is missing.
"""

from __future__ import annotations

import argparse
import csv
import datetime as _dt
import glob
import json
import os
import sys

from . import baseline
from . import config as _config
from . import features
from . import normalize as _normalize


def _utc_now_iso() -> str:
    return _dt.datetime.now(_dt.timezone.utc).isoformat()


def _to_label(value):
    s = (value or "").strip() if isinstance(value, str) else value
    if s in (None, ""):
        return None
    return int(s)


def load_benchmark(path, cols):
    """Load the long-format benchmark. Returns samples grouped by sample_id.

    Each row: sample_id, role ('clean'|'variant'), url, optional label. URLs are
    kept in memory only for featurization and never written out.
    """
    sid_c, role_c, url_c, label_c = (
        cols["sample_id"], cols["role"], cols["url"], cols["label"])
    samples = {}
    order = []
    with open(path, "r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        missing = [c for c in (sid_c, role_c, url_c) if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"{path}: missing required column(s) {missing!r}; "
                             f"got {reader.fieldnames!r}")
        for row in reader:
            sid = row[sid_c]
            role = (row[role_c] or "").strip().lower()
            if role not in ("clean", "variant"):
                raise ValueError(f"{path}: role must be 'clean' or 'variant', got {role!r}")
            label = _to_label(row.get(label_c)) if label_c in (reader.fieldnames or []) else None
            if sid not in samples:
                samples[sid] = {"clean": None, "variants": []}
                order.append(sid)
            entry = {"url": row[url_c], "label": label}
            if role == "clean":
                if samples[sid]["clean"] is not None:
                    raise ValueError(f"{path}: sample {sid!r} has more than one clean row")
                samples[sid]["clean"] = entry
            else:
                samples[sid]["variants"].append(entry)
    return samples, order


def _featurize(url, apply_norm, policy):
    changed = invalid_idn = 0
    if apply_norm:
        res = _normalize.normalize_url(url, policy)
        url_for_features = res.normalized
        changed = 1 if res.changed else 0
        invalid_idn = 1 if res.invalid_idn else 0
    else:
        url_for_features = url
    return features.vectorize(url_for_features), changed, invalid_idn


def _class_metrics(y, pred, scores):
    from sklearn.metrics import precision_score, recall_score, f1_score, roc_auc_score
    tp = fp = tn = fn = 0
    for t, p in zip(y, pred):
        if p == 1 and t == 1:
            tp += 1
        elif p == 1 and t == 0:
            fp += 1
        elif p == 0 and t == 0:
            tn += 1
        else:
            fn += 1
    try:
        roc_auc = float(roc_auc_score(y, scores)) if len(set(y)) > 1 else None
    except ValueError:
        roc_auc = None
    return {
        "n": len(y),
        "precision": float(precision_score(y, pred, zero_division=0)),
        "recall": float(recall_score(y, pred, zero_division=0)),
        "f1": float(f1_score(y, pred, zero_division=0)),
        "roc_auc": roc_auc,
        "false_positive_rate": (fp / (fp + tn)) if (fp + tn) else 0.0,
        "confusion": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
    }


def evaluate_model(model, samples, order, threshold, apply_norm, policy):
    """Compute aggregate robustness metrics for one model. URL-free output."""
    # Build clean and variant index with inherited labels + per-sample mapping.
    clean_X, clean_y, clean_sid = [], [], []
    var_X, var_y, var_sid = [], [], []
    changed = {"clean": 0, "variant": 0}
    invalid_idn = {"clean": 0, "variant": 0}

    for sid in order:
        s = samples[sid]
        clean = s["clean"]
        if clean is None:
            continue
        xc, ch, bad = _featurize(clean["url"], apply_norm, policy)
        clean_X.append(xc); clean_sid.append(sid); clean_y.append(clean["label"])
        changed["clean"] += ch; invalid_idn["clean"] += bad
        for v in s["variants"]:
            xv, ch, bad = _featurize(v["url"], apply_norm, policy)
            var_X.append(xv); var_sid.append(sid)
            var_y.append(v["label"] if v["label"] is not None else clean["label"])
            changed["variant"] += ch; invalid_idn["variant"] += bad

    clean_scores = baseline.predict_scores(model, clean_X) if clean_X else []
    var_scores = baseline.predict_scores(model, var_X) if var_X else []
    clean_pred = [1 if s >= threshold else 0 for s in clean_scores]
    var_pred = [1 if s >= threshold else 0 for s in var_scores]

    out = {"changed_under_normalization": changed, "invalid_idn": invalid_idn}

    # Classification metrics require labels on the respective set. When labels
    # are absent the evaluator runs in consistency-only mode: label-based
    # metrics are marked unavailable; consistency and score drift still report.
    clean_labeled = bool(clean_y) and all(v is not None for v in clean_y)
    var_labeled = bool(var_y) and all(v is not None for v in var_y)
    labels_available = clean_labeled and var_labeled
    out["mode"] = "label_based" if labels_available else "consistency_only"
    out["labels_available"] = labels_available
    out["clean"] = _class_metrics(clean_y, clean_pred, clean_scores) if clean_labeled else None
    out["variant"] = _class_metrics(var_y, var_pred, var_scores) if var_labeled else None
    if out["clean"] and out["variant"]:
        out["performance_change"] = {
            f"{m}_delta": out["variant"][m] - out["clean"][m]
            for m in ("precision", "recall", "f1", "false_positive_rate")
        }
        out["label_based_metrics_status"] = "available"
    else:
        out["performance_change"] = None
        out["label_based_metrics_status"] = "unavailable_no_labels"

    # Prediction consistency + score drift: each variant vs its sample's clean.
    # Score = phishing-class score in [0,1]; drift is a model-output change only.
    clean_pred_by_sid = {sid: p for sid, p in zip(clean_sid, clean_pred)}
    clean_score_by_sid = {sid: s for sid, s in zip(clean_sid, clean_scores)}
    n_pairs = consistent = flip_to_phishing = flip_to_benign = 0
    abs_sum = signed_sum = 0.0
    for sid, vp, vs in zip(var_sid, var_pred, var_scores):
        cp = clean_pred_by_sid.get(sid)
        if cp is None:
            continue
        n_pairs += 1
        if vp == cp:
            consistent += 1
        elif cp == 1 and vp == 0:
            flip_to_benign += 1
        elif cp == 0 and vp == 1:
            flip_to_phishing += 1
        delta = vs - clean_score_by_sid[sid]
        abs_sum += abs(delta)
        signed_sum += delta
    out["consistency"] = {
        "n_pairs": n_pairs,
        "consistent": consistent,
        "consistency_rate": (consistent / n_pairs) if n_pairs else None,
        "flip_to_phishing": flip_to_phishing,  # clean benign -> variant phishing
        "flip_to_benign": flip_to_benign,      # clean phishing -> variant benign
    }
    out["score_drift"] = {
        "n_pairs": n_pairs,
        # phishing-class score change, variant minus its clean sample:
        "mean_abs_score_change": (abs_sum / n_pairs) if n_pairs else None,
        "mean_signed_score_change": (signed_sum / n_pairs) if n_pairs else None,
    }
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m src.evaluate",
        description="Offline robustness evaluation against a supplied benchmark.",
    )
    parser.add_argument("--benchmark", required=True, help="local benchmark CSV")
    parser.add_argument("--models-dir", required=True,
                        help="dir of trained .joblib artifacts (results/<run_id>/models)")
    parser.add_argument("--config", required=True,
                        help="the config the models were trained with (for normalization/threshold)")
    parser.add_argument("--out", default=None, help="output dir (default: alongside models-dir)")
    args = parser.parse_args(argv)

    cfg = _config.load_config(args.config)
    threshold = cfg.get("threshold", 0.5)
    norm_cfg = cfg.get("normalization", {}) or {}
    apply_norm = norm_cfg.get("enabled", False)
    policy = norm_cfg.get("policy", {}) or {}
    effective_policy = dict(_normalize.DEFAULT_POLICY); effective_policy.update(policy)
    eval_cols = {
        "sample_id": "sample_id", "role": "role", "url": "url", "label": "label",
    }
    eval_cols.update(cfg.get("evaluation", {}).get("columns", {}))

    if not os.path.isfile(args.benchmark):
        print(f"ERROR: benchmark not found at {args.benchmark!r}. Supply a local, "
              f"authorized benchmark; nothing is downloaded.", file=sys.stderr)
        return 2
    model_paths = sorted(glob.glob(os.path.join(args.models_dir, "*.joblib")))
    if not model_paths:
        print(f"ERROR: no .joblib model artifacts in {args.models_dir!r}. Train "
              f"with src.train first.", file=sys.stderr)
        return 2

    samples, order = load_benchmark(args.benchmark, eval_cols)
    n_variants = sum(len(samples[s]["variants"]) for s in order)
    n_with_variants = sum(1 for s in order if samples[s]["variants"])

    import joblib

    results = {
        "timestamp_utc": _utc_now_iso(),
        "stage": "robustness_eval",
        "threshold": threshold,
        "feature_version": features.FEATURE_VERSION,
        "config_sha256": _config.file_sha256(args.config),
        "benchmark_sha256": _config.file_sha256(args.benchmark),
        "normalization": {"enabled": apply_norm, "effective_policy": effective_policy},
        "counts": {
            "n_samples": len(order),
            "n_clean": sum(1 for s in order if samples[s]["clean"] is not None),
            "n_variants": n_variants,
            "samples_with_variants": n_with_variants,
        },
        "models": {},
    }
    for mp in model_paths:
        name = os.path.splitext(os.path.basename(mp))[0]
        model = joblib.load(mp)
        results["models"][name] = evaluate_model(
            model, samples, order, threshold, apply_norm, effective_policy)

    out_dir = args.out or os.path.dirname(args.models_dir.rstrip("/")) or "."
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "robustness_eval.json"), "w", encoding="utf-8") as fh:
        json.dump(results, fh, indent=2, sort_keys=True)
    print(json.dumps(results, indent=2, sort_keys=True))
    print(f"\nWrote URL-free robustness summary to {out_dir} (git-ignored).",
          file=sys.stderr)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
