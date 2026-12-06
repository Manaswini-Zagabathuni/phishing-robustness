"""Offline ingestion, validation, label mapping, and deduplication for local
URL datasets. Standard library only.

Offline/defensive contract: this module only reads a local file and manipulates
strings. It NEVER visits, resolves, fetches, or executes any URL, and makes no
network request. URLs are inert strings. See ../docs/ethics-and-scope.md.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlsplit


@dataclass
class UrlRecord:
    """One validated, deduplicated row. `raw_url` is preserved verbatim."""
    raw_url: str
    normalized_url: str
    host: str
    label: int


@dataclass
class IngestReport:
    total_rows: int = 0
    valid_rows: int = 0
    dropped_malformed: int = 0
    malformed_reasons: Dict[str, int] = field(default_factory=dict)
    dropped_unmapped_label: int = 0
    duplicates_removed: int = 0
    unique_rows: int = 0
    class_counts: Dict[int, int] = field(default_factory=dict)


class SchemaError(ValueError):
    """Raised when required columns are missing or a label cannot be mapped."""


# --- URL string handling (no network) ------------------------------------

def parse_and_normalize(
    raw_url: str,
    require_scheme: bool = True,
    require_host: bool = True,
    lowercase_scheme_and_host: bool = True,
) -> Tuple[Optional[Tuple[str, str]], Optional[str]]:
    """Parse and conservatively normalize a URL *string*.

    Returns ((normalized_url, host), None) on success, or (None, reason) if the
    string is malformed. The path/query/fragment case is preserved; only the
    scheme and host (netloc) are lowercased.
    """
    try:
        parts = urlsplit(raw_url.strip())
    except ValueError:
        return None, "unparseable"
    scheme = parts.scheme
    host = parts.hostname  # already lowercased by urlsplit; port/brackets removed
    if require_scheme and not scheme:
        return None, "missing_scheme"
    if require_host and not host:
        return None, "missing_host"
    scheme_out = scheme.lower() if (lowercase_scheme_and_host and scheme) else scheme
    netloc = parts.netloc.lower() if lowercase_scheme_and_host else parts.netloc
    normalized = f"{scheme_out}://{netloc}{parts.path}"
    if parts.query:
        normalized += "?" + parts.query
    if parts.fragment:
        normalized += "#" + parts.fragment
    return (normalized, host or ""), None


def dedup_key(
    normalized_url: str,
    collapse_trailing_slash: bool = True,
    collapse_leading_www: bool = True,
) -> str:
    """Build a deduplication key from a normalized URL (not stored as the URL).

    HTTP and HTTPS are kept DISTINCT: the scheme is part of the key, so
    `http://x` and `https://x` are never treated as duplicates. Near-duplicate
    detection beyond the trivial trailing-slash / leading-`www.` collapses is
    NOT implemented.
    """
    parts = urlsplit(normalized_url)
    scheme = parts.scheme
    host = parts.hostname or ""
    if collapse_leading_www and host.startswith("www."):
        host = host[4:]
    port = f":{parts.port}" if parts.port else ""
    path = parts.path
    if collapse_trailing_slash and path.endswith("/") and path != "/":
        path = path.rstrip("/")
    key = f"{scheme}://{host}{port}{path}"
    if parts.query:
        key += "?" + parts.query
    if parts.fragment:
        key += "#" + parts.fragment
    return key


def map_label(raw_label: str, mapping: Dict[str, int]) -> Optional[int]:
    """Map a raw label value (compared as a trimmed string) to canonical {0,1}.

    Returns None if the raw value is not in the explicit mapping.
    """
    key = str(raw_label).strip()
    if key not in mapping:
        return None
    value = mapping[key]
    if value not in (0, 1):
        raise SchemaError(f"label mapping must target 0 or 1, got {value!r}")
    return value


# --- Ingestion pipeline ----------------------------------------------------

def prepare_records(
    rows,
    url_column: str,
    label_column: str,
    label_mapping: Dict[str, int],
    on_unmapped: str = "error",
    validation: Optional[dict] = None,
    deduplication: Optional[dict] = None,
) -> Tuple[List[UrlRecord], IngestReport]:
    """Validate, label-map, and deduplicate an iterable of dict rows.

    `rows` is any iterable of mappings (e.g. csv.DictReader). Nothing is read
    from the network. Returns the unique records and a counts report.

    An EXPLICIT, non-empty `label_mapping` is required; there is no assumed
    default mapping. Unmapped label values raise `SchemaError` by default
    (`on_unmapped="error"`); pass `on_unmapped="drop"` to drop+count them.
    """
    if not label_mapping:
        raise SchemaError(
            "an explicit, non-empty label mapping is required before processing; "
            "no default mapping is assumed"
        )
    if on_unmapped not in ("error", "drop"):
        raise SchemaError(f"on_unmapped must be 'error' or 'drop', got {on_unmapped!r}")
    validation = validation or {}
    deduplication = deduplication or {}
    report = IngestReport()
    seen: Dict[str, bool] = {}
    records: List[UrlRecord] = []

    for row in rows:
        report.total_rows += 1
        if url_column not in row or label_column not in row:
            raise SchemaError(
                f"missing required column(s); expected {url_column!r} and "
                f"{label_column!r}, got {list(row.keys())!r}"
            )
        raw_url = row[url_column]
        raw_label = row[label_column]

        parsed, reason = parse_and_normalize(
            raw_url or "",
            require_scheme=validation.get("require_scheme", True),
            require_host=validation.get("require_host", True),
            lowercase_scheme_and_host=validation.get("lowercase_scheme_and_host", True),
        )
        if parsed is None:
            report.dropped_malformed += 1
            report.malformed_reasons[reason] = report.malformed_reasons.get(reason, 0) + 1
            continue

        label = map_label(raw_label, label_mapping)
        if label is None:
            if on_unmapped == "error":
                raise SchemaError(f"unmapped label value {str(raw_label).strip()!r}")
            report.dropped_unmapped_label += 1
            continue

        report.valid_rows += 1
        normalized_url, host = parsed
        key = dedup_key(
            normalized_url,
            collapse_trailing_slash=deduplication.get("collapse_trailing_slash", True),
            collapse_leading_www=deduplication.get("collapse_leading_www", True),
        )
        if deduplication.get("exact_normalized_url", True):
            if key in seen:
                report.duplicates_removed += 1
                continue
            seen[key] = True

        records.append(UrlRecord(raw_url=raw_url, normalized_url=normalized_url,
                                 host=host, label=label))
        report.class_counts[label] = report.class_counts.get(label, 0) + 1

    report.unique_rows = len(records)
    return records, report


def read_csv_rows(path: str):
    """Yield dict rows from a local CSV file. Reads the filesystem only."""
    with open(path, "r", encoding="utf-8", newline="") as fh:
        yield from csv.DictReader(fh)
