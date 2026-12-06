"""Deterministic, domain-disjoint, balance-aware train/validation/test split.

Standard library only. Registered domains come from an offline PSL snapshot
(see psl.py); no network, DNS, or HTTP is ever used.

Guarantees and non-guarantees (see ../docs/stage2-data-plan.md):
  * HARD, for ASSIGNED rows only: no grouping key (registered domain, or
    canonical IP for IP-literal hosts) is split across train/val/test, and no
    exact (deduplicated) URL appears in more than one split.
  * Rows WITHOUT a grouping key — a host with no registered domain, or an
    invalid IDN — are NOT given a false disjointness guarantee. They are
    quarantined (excluded from all splits) and counted, or the run fails, per
    `on_ungroupable`.
  * TARGETS ONLY: split sizes and per-class balance are *approached* by a
    deterministic greedy heuristic and the achieved values + deviations are
    reported. They are NOT guaranteed (whole groups are assigned atomically).
"""

from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass, field
from typing import Dict, List, Tuple

from .psl import PublicSuffixList, canonical_ip, is_ip_literal, to_idna_ascii

SPLITS = ("train", "validation", "test")


class LeakageError(AssertionError):
    """Raised when a hard leakage check fails; no split output should be used."""


class UngroupableHostError(ValueError):
    """Raised when on_ungroupable='error' and a row has no grouping key."""


@dataclass
class SplitReport:
    assignment: Dict[str, str]
    group_split_of_record: List[str]                 # per-record split or None
    sizes: Dict[str, int] = field(default_factory=dict)
    target_sizes: Dict[str, float] = field(default_factory=dict)
    class_counts: Dict[str, Dict[int, int]] = field(default_factory=dict)
    target_class_counts: Dict[str, Dict[int, float]] = field(default_factory=dict)
    size_deviation: Dict[str, float] = field(default_factory=dict)
    class_deviation: Dict[str, Dict[int, float]] = field(default_factory=dict)
    n_groups: int = 0
    n_records_assigned: int = 0
    quarantined_records: int = 0
    quarantine_counts: Dict[str, int] = field(default_factory=dict)
    quarantined_indices: List[Tuple[int, str]] = field(default_factory=list)
    checks: Dict[str, bool] = field(default_factory=dict)
    host_overlap: Dict[str, int] = field(default_factory=dict)
    objective: str = ""


def _order_key(seed, key: str) -> str:
    return hmac.new(str(seed).encode("utf-8"), key.encode("utf-8"),
                    hashlib.sha256).hexdigest()


def group_records(records, psl: PublicSuffixList,
                  ip_literal_policy: str = "group_by_canonical_ip",
                  on_ungroupable: str = "quarantine"):
    """Group record indices by grouping key.

    Grouping key is the registered domain (computed from the IDNA-ASCII host),
    or ``ip:<canonical>`` for IP-literal hosts. Hosts that are invalid IDNs or
    have no registered domain are quarantined (or raise, if on_ungroupable=
    'error'). IDNA normalization affects GROUPING ONLY; the record's raw URL and
    host are untouched.

    Returns (groups, group_meta, group_key_of_record, quarantined, counts).
    """
    groups: Dict[str, List[int]] = {}
    group_meta: Dict[str, Dict] = {}
    group_key_of_record: List[str] = [None] * len(records)
    quarantined: List[Tuple[int, str]] = []
    counts = {"invalid_idn": 0, "no_registered_domain": 0, "ip_excluded": 0}

    def _quarantine(idx, reason):
        counts[reason] = counts.get(reason, 0) + 1
        if on_ungroupable == "error" and reason != "ip_excluded":
            raise UngroupableHostError(f"{reason} for host {records[idx].host!r}")
        quarantined.append((idx, reason))

    for idx, rec in enumerate(records):
        host = rec.host
        if is_ip_literal(host):
            if ip_literal_policy == "exclude":
                _quarantine(idx, "ip_excluded")
                continue
            key = f"ip:{canonical_ip(host)}"
        else:
            ascii_host = to_idna_ascii(host)
            if ascii_host is None:
                _quarantine(idx, "invalid_idn")
                continue
            rd = psl.registered_domain(ascii_host)
            if rd is None:
                _quarantine(idx, "no_registered_domain")
                continue
            key = rd
        groups.setdefault(key, []).append(idx)
        meta = group_meta.setdefault(key, {"size": 0, "classes": {}})
        meta["size"] += 1
        meta["classes"][rec.label] = meta["classes"].get(rec.label, 0) + 1
        group_key_of_record[idx] = key

    return groups, group_meta, group_key_of_record, quarantined, counts


def assign_splits(group_meta: Dict[str, Dict], ratios: Dict[str, float], seed,
                  size_tolerance: float = 0.02):
    """Deterministic greedy assignment of whole groups toward size & class targets.

    HEURISTIC (not an optimizer): groups are visited largest-first (descending
    size, with a seed-derived tie-break); each is placed in the split with the
    largest *normalized* remaining
    deficit, so that the size deficit (as a fraction of the split's size target)
    and the class-balance deficit (mean over classes, each as a fraction of the
    split's class target) are directly comparable and weighted equally. A soft
    cap discourages, but never forbids, exceeding a split's size target by more
    than `size_tolerance`.
    """
    total = sum(m["size"] for m in group_meta.values())
    class_labels = sorted({c for m in group_meta.values() for c in m["classes"]})
    global_classes = {c: sum(m["classes"].get(c, 0) for m in group_meta.values())
                      for c in class_labels}

    targets = {
        s: {"size": ratios[s] * total,
            "classes": {c: ratios[s] * global_classes[c] for c in class_labels}}
        for s in SPLITS
    }
    current = {s: {"size": 0, "classes": {c: 0 for c in class_labels}} for s in SPLITS}
    assignment: Dict[str, str] = {}

    # Largest groups first (descending size), with the seeded HMAC key as a
    # deterministic tie-break. Placing the biggest atomic groups while every
    # split is still empty lets them flow to the split with the largest deficit
    # (normally train) instead of landing late in a small split and skewing its
    # class balance; the many singletons placed last then fine-tune size and
    # class counts. Fully deterministic, and still a heuristic -- exact size and
    # class balance remain NOT guaranteed.
    ordered = sorted(group_meta.items(),
                     key=lambda kv: (-kv[1]["size"], _order_key(seed, kv[0])))

    for key, meta in ordered:
        best_split, best_score = None, None
        for s in SPLITS:
            size_t = targets[s]["size"]
            size_deficit = (size_t - current[s]["size"]) / size_t if size_t > 0 else 0.0
            cdefs = []
            for c in class_labels:
                ct = targets[s]["classes"][c]
                if ct > 0:
                    cdefs.append((ct - current[s]["classes"][c]) / ct)
            class_deficit = sum(cdefs) / len(cdefs) if cdefs else 0.0
            score = 0.5 * size_deficit + 0.5 * class_deficit
            # Soft, normalized overflow penalty (discourage, never forbid).
            cap = size_t * (1.0 + size_tolerance)
            overflow = max(0.0, (current[s]["size"] + meta["size"]) - cap)
            score -= (overflow / size_t if size_t > 0 else overflow) * 1000.0
            if best_score is None or score > best_score:  # ties -> first in SPLITS
                best_score, best_split = score, s
        assignment[key] = best_split
        current[best_split]["size"] += meta["size"]
        for c, n in meta["classes"].items():
            current[best_split]["classes"][c] += n

    return assignment, targets, current, class_labels


def run_leakage_checks(records, group_key_of_record, assignment,
                       assert_domain_disjoint=True, assert_no_exact_url_overlap=True,
                       report_host_overlap=True):
    """Verify hard invariants for ASSIGNED rows; raise LeakageError on failure."""
    checks: Dict[str, bool] = {}

    groups_per_split = {s: set() for s in SPLITS}
    for key, s in assignment.items():
        groups_per_split[s].add(key)
    disjoint = (
        not (groups_per_split["train"] & groups_per_split["validation"])
        and not (groups_per_split["train"] & groups_per_split["test"])
        and not (groups_per_split["validation"] & groups_per_split["test"])
    )
    # Key name kept as "domain_disjoint" for stability; it now covers all
    # grouping keys (registered domain and canonical IP).
    checks["domain_disjoint"] = disjoint
    if assert_domain_disjoint and not disjoint:
        raise LeakageError("a grouping key was assigned to more than one split")

    urls_per_split = {s: set() for s in SPLITS}
    for idx, rec in enumerate(records):
        key = group_key_of_record[idx]
        if key is not None:
            urls_per_split[assignment[key]].add(rec.normalized_url)
    no_url_overlap = (
        not (urls_per_split["train"] & urls_per_split["validation"])
        and not (urls_per_split["train"] & urls_per_split["test"])
        and not (urls_per_split["validation"] & urls_per_split["test"])
    )
    checks["no_exact_url_overlap"] = no_url_overlap
    if assert_no_exact_url_overlap and not no_url_overlap:
        raise LeakageError("exact URL present in more than one split")

    host_overlap: Dict[str, int] = {}
    if report_host_overlap:
        hosts_per_split = {s: set() for s in SPLITS}
        for idx, rec in enumerate(records):
            key = group_key_of_record[idx]
            if key is not None:
                hosts_per_split[assignment[key]].add(rec.host)
        host_overlap = {
            "train|validation": len(hosts_per_split["train"] & hosts_per_split["validation"]),
            "train|test": len(hosts_per_split["train"] & hosts_per_split["test"]),
            "validation|test": len(hosts_per_split["validation"] & hosts_per_split["test"]),
        }
    return checks, host_overlap


OBJECTIVE_DESC = (
    "greedy heuristic: place each group (visited largest-first: descending group "
    "size, with a seeded HMAC tie-break) into the "
    "split with the largest normalized remaining deficit, weighting size deficit "
    "(fraction of size target) and mean per-class deficit (fraction of class "
    "target) equally; soft normalized overflow penalty beyond size_tolerance"
)


def prepare_splits(records, psl: PublicSuffixList, split_cfg: dict,
                   leakage_cfg: dict,
                   ip_literal_policy: str = "group_by_canonical_ip",
                   on_ungroupable: str = "quarantine") -> SplitReport:
    """Full split pipeline: group -> assign -> deviations -> leakage checks."""
    ratios = dict(split_cfg.get("ratios", {"train": 0.7, "validation": 0.15, "test": 0.15}))
    total_ratio = sum(ratios.values())
    if abs(total_ratio - 1.0) > 1e-9:
        ratios = {k: v / total_ratio for k, v in ratios.items()}
    seed = split_cfg.get("seed", 42)
    size_tolerance = split_cfg.get("size_tolerance", 0.02)

    groups, group_meta, group_key_of_record, quarantined, counts = group_records(
        records, psl, ip_literal_policy=ip_literal_policy, on_ungroupable=on_ungroupable)
    assignment, targets, current, class_labels = assign_splits(
        group_meta, ratios, seed, size_tolerance)

    report = SplitReport(
        assignment=assignment,
        group_split_of_record=[assignment.get(k) if k is not None else None
                               for k in group_key_of_record],
        n_groups=len(group_meta),
        n_records_assigned=sum(len(v) for v in groups.values()),
        quarantined_records=len(quarantined),
        quarantine_counts=counts,
        quarantined_indices=quarantined,
        objective=OBJECTIVE_DESC,
    )
    for s in SPLITS:
        report.sizes[s] = current[s]["size"]
        report.target_sizes[s] = targets[s]["size"]
        report.class_counts[s] = dict(current[s]["classes"])
        report.target_class_counts[s] = dict(targets[s]["classes"])
        report.size_deviation[s] = current[s]["size"] - targets[s]["size"]
        report.class_deviation[s] = {
            c: current[s]["classes"][c] - targets[s]["classes"][c] for c in class_labels
        }

    checks, host_overlap = run_leakage_checks(
        records, group_key_of_record, assignment,
        assert_domain_disjoint=leakage_cfg.get("assert_domain_disjoint", True),
        assert_no_exact_url_overlap=leakage_cfg.get("assert_no_exact_url_overlap", True),
        report_host_overlap=leakage_cfg.get("report_host_overlap", True),
    )
    report.checks = checks
    report.host_overlap = host_overlap
    return report
