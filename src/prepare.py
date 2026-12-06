"""CLI: offline data preparation for a LOCAL, authorized URL dataset.

    python -m src.prepare --config configs/data_prep.yaml

What it does, entirely offline (no network/DNS/HTTP/browser, ever):
  1. loads the config and the local dataset CSV;
  2. validates URL-string + label fields, applies the explicit label mapping,
     preserves raw strings, and deduplicates (reporting malformed and duplicate
     counts);
  3. computes registered domains from a LOCAL Public Suffix List snapshot;
  4. produces deterministic, domain-disjoint train/validation/test splits that
     approach the target sizes and class balance, and reports deviations;
  5. runs hard leakage checks and, only if they pass, writes URL-bearing split
     manifests plus a summary into the results directory.

Nothing is downloaded. If the PSL snapshot or the dataset is missing, the run
fails clearly and writes no output.

NOTE: this has been run to produce the prepared splits under the git-ignored
results directory. The split manifests contain URLs, so they are written only
under that git-ignored directory and must never be committed. Dataset provenance
and authorization are recorded in ../data/README.md.
"""

from __future__ import annotations

import argparse
import csv
import datetime as _dt
import json
import os
import sys

from . import config as _config
from . import load_data
from .psl import PublicSuffixList
from .split import SPLITS, prepare_splits


def _run_id() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def build_summary(cfg_path, cfg, data_sha, psl_path, ingest_report, split_report) -> dict:
    """URL-free summary safe to keep as a run artifact."""
    return {
        "run_id": _run_id(),
        "timestamp_utc": _dt.datetime.now(_dt.timezone.utc).isoformat(),
        "stage": "data-prep",
        "config_path": cfg_path,
        "config_sha256": _config.file_sha256(cfg_path),
        "dataset_sha256": data_sha,
        "psl_snapshot_path": psl_path,
        "psl_snapshot_id": cfg.get("registered_domain", {}).get("psl_snapshot_id"),
        "seed": cfg.get("split", {}).get("seed"),
        "ingest": {
            "total_rows": ingest_report.total_rows,
            "valid_rows": ingest_report.valid_rows,
            "dropped_malformed": ingest_report.dropped_malformed,
            "malformed_reasons": ingest_report.malformed_reasons,
            "dropped_unmapped_label": ingest_report.dropped_unmapped_label,
            "duplicates_removed": ingest_report.duplicates_removed,
            "unique_rows": ingest_report.unique_rows,
            "class_counts": ingest_report.class_counts,
        },
        "split": {
            "objective": split_report.objective,
            "n_groups": split_report.n_groups,
            "n_records_assigned": split_report.n_records_assigned,
            "quarantined_records": split_report.quarantined_records,
            "quarantine_counts": split_report.quarantine_counts,
            "sizes": split_report.sizes,
            "target_sizes": split_report.target_sizes,
            "size_deviation": split_report.size_deviation,
            "class_counts": split_report.class_counts,
            "target_class_counts": split_report.target_class_counts,
            "class_deviation": split_report.class_deviation,
            "checks": split_report.checks,
            "host_overlap": split_report.host_overlap,
        },
    }


def write_outputs(results_dir, run_id, records, split_report, summary,
                  write_manifests=True):
    """Write a URL-free summary (tracked-safe) and URL-bearing manifests.

    Manifests live under results/<run_id>/ which is git-ignored. They are never
    to be committed (they contain URLs).
    """
    run_dir = os.path.join(results_dir, run_id)
    os.makedirs(run_dir, exist_ok=True)
    with open(os.path.join(run_dir, "summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, sort_keys=True)
    if write_manifests:
        for s in SPLITS:
            path = os.path.join(run_dir, f"{s}.csv")
            with open(path, "w", encoding="utf-8", newline="") as fh:
                w = csv.writer(fh)
                w.writerow(["url", "normalized_url", "host", "label"])
                for idx, rec in enumerate(records):
                    if split_report.group_split_of_record[idx] == s:
                        w.writerow([rec.raw_url, rec.normalized_url, rec.host, rec.label])
        # Quarantined rows (no grouping key) are written separately, never into
        # any split. Like the split manifests, this file contains URLs and lives
        # under the git-ignored results dir.
        if split_report.quarantined_indices:
            with open(os.path.join(run_dir, "quarantine.csv"), "w",
                      encoding="utf-8", newline="") as fh:
                w = csv.writer(fh)
                w.writerow(["url", "normalized_url", "host", "label", "reason"])
                for idx, reason in split_report.quarantined_indices:
                    rec = records[idx]
                    w.writerow([rec.raw_url, rec.normalized_url, rec.host, rec.label, reason])
    return run_dir


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m src.prepare",
        description="Offline data preparation for a local, authorized URL dataset.",
    )
    parser.add_argument("--config", required=True, help="path to data_prep.yaml")
    args = parser.parse_args(argv)

    cfg = _config.load_config(args.config)

    data_path = _config.require(cfg, "input", "data_path")
    url_column = cfg["input"].get("url_column", "url")
    label_column = cfg["input"].get("label_column", "label")
    label_cfg = _config.require(cfg, "labels")
    raw_mapping = _config.require(cfg, "labels", "mapping")
    # An explicit, non-empty mapping is required; no default is assumed.
    if not raw_mapping:
        print("ERROR: labels.mapping is required and must be non-empty. Set an "
              "explicit mapping from the dataset's raw label values to the "
              "canonical {0,1} before processing.", file=sys.stderr)
        return 2
    mapping = {str(k): int(v) for k, v in raw_mapping.items()}
    on_unmapped = label_cfg.get("on_unmapped", "error")

    rd_cfg = cfg.get("registered_domain", {})
    psl_path = rd_cfg.get("psl_snapshot_path")
    psl_id = rd_cfg.get("psl_snapshot_id")
    ip_policy = rd_cfg.get("ip_literal_policy", "group_by_canonical_ip")
    on_ungroupable = rd_cfg.get("on_ungroupable", "quarantine")

    # The PSL snapshot version must be pinned before real processing.
    if not psl_id or str(psl_id).strip().upper() == "UNRESOLVED":
        print("ERROR: registered_domain.psl_snapshot_id must be pinned to a "
              "specific local PSL snapshot version before processing. The list "
              "is never downloaded.", file=sys.stderr)
        return 2

    # Fail clearly on missing local inputs; never fetch anything.
    if not data_path or not os.path.isfile(data_path):
        print(f"ERROR: dataset not found at {data_path!r}. Supply a local, "
              f"authorized dataset; nothing is downloaded.", file=sys.stderr)
        return 2
    psl = PublicSuffixList.load(psl_path)  # raises PSLSnapshotMissing if absent

    records, ingest_report = load_data.prepare_records(
        load_data.read_csv_rows(data_path),
        url_column=url_column,
        label_column=label_column,
        label_mapping=mapping,
        on_unmapped=on_unmapped,
        validation=cfg.get("validation", {}),
        deduplication=cfg.get("deduplication", {}),
    )

    split_report = prepare_splits(
        records, psl,
        split_cfg=cfg.get("split", {}),
        leakage_cfg=cfg.get("leakage_checks", {}),
        ip_literal_policy=ip_policy,
        on_ungroupable=on_ungroupable,
    )

    summary = build_summary(args.config, cfg, _config.file_sha256(data_path),
                            psl_path, ingest_report, split_report)

    out_cfg = cfg.get("output", {})
    run_dir = write_outputs(
        out_cfg.get("results_dir", "results"), summary["run_id"],
        records, split_report,
        summary=summary,
        write_manifests=out_cfg.get("write_split_manifests", True),
    )
    print(json.dumps(summary, indent=2, sort_keys=True))
    print(f"\nWrote run artifacts to {run_dir} (git-ignored; manifests contain URLs).",
          file=sys.stderr)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
