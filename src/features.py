"""Deterministic lexical and structural features of a URL *string*.

Offline/defensive contract: every feature is computed from the URL text alone
using the Python standard library (`urllib.parse`) and `psl.is_ip_literal` (a
string check). The URL is NEVER fetched, resolved (DNS), or executed, and no
network request is made. URLs are inert strings. See ../docs/ethics-and-scope.md.

Features are deterministic (a pure function of the input string) and returned in
a fixed order (`FEATURE_NAMES`) so that vectors are stable across runs.
"""

from __future__ import annotations

from typing import Dict, List
from urllib.parse import urlsplit

from .psl import is_ip_literal, normalize_host

# Fixed feature order. Changing this changes the model's input space, so treat
# it as versioned (see FEATURE_VERSION).
FEATURE_VERSION = "1"
FEATURE_NAMES: List[str] = [
    "url_length",
    "scheme_is_https",
    "host_length",
    "path_length",
    "query_length",
    "fragment_length",
    "num_dots",
    "num_hyphens",
    "num_underscores",
    "num_slashes",
    "num_digits",
    "num_special_chars",
    "digit_ratio",
    "num_host_labels",
    "tld_length",
    "has_ip_literal_host",
    "has_at_symbol",
    "has_punycode_label",
    "has_port",
    "num_query_params",
    "num_path_segments",
    "num_percent_encodings",
    "longest_token_length",
]

_SPECIAL = set("!\"#$%&'()*+,;=:?@[]~`^{}|<>\\ ")


def _longest_token_length(text: str) -> int:
    longest = cur = 0
    for ch in text:
        if ch.isalnum():
            cur += 1
            longest = max(longest, cur)
        else:
            cur = 0
    return longest


def extract_features(url: str) -> Dict[str, float]:
    """Return the fixed-order feature dict for a single URL string.

    Robust to malformed input: anything unparseable yields zeros for the
    host/path-derived features rather than raising.
    """
    text = url or ""
    try:
        parts = urlsplit(text.strip())
    except ValueError:
        parts = urlsplit("")
    host = normalize_host(parts.hostname) or ""
    path = parts.path or ""
    query = parts.query or ""
    fragment = parts.fragment or ""
    host_labels = [lab for lab in host.split(".") if lab] if host else []

    num_digits = sum(ch.isdigit() for ch in text)
    try:
        has_port = 1.0 if parts.port is not None else 0.0
    except ValueError:
        has_port = 0.0

    feats: Dict[str, float] = {
        "url_length": float(len(text)),
        "scheme_is_https": 1.0 if parts.scheme.lower() == "https" else 0.0,
        "host_length": float(len(host)),
        "path_length": float(len(path)),
        "query_length": float(len(query)),
        "fragment_length": float(len(fragment)),
        "num_dots": float(text.count(".")),
        "num_hyphens": float(text.count("-")),
        "num_underscores": float(text.count("_")),
        "num_slashes": float(text.count("/")),
        "num_digits": float(num_digits),
        "num_special_chars": float(sum(ch in _SPECIAL for ch in text)),
        "digit_ratio": (num_digits / len(text)) if text else 0.0,
        "num_host_labels": float(len(host_labels)),
        "tld_length": float(len(host_labels[-1])) if host_labels else 0.0,
        "has_ip_literal_host": 1.0 if is_ip_literal(host) else 0.0,
        "has_at_symbol": 1.0 if "@" in text else 0.0,
        "has_punycode_label": 1.0 if any(lab.startswith("xn--") for lab in host_labels) else 0.0,
        "has_port": has_port,
        "num_query_params": float(len([p for p in query.split("&") if p])) if query else 0.0,
        "num_path_segments": float(len([s for s in path.split("/") if s])) if path else 0.0,
        "num_percent_encodings": float(text.count("%")),
        "longest_token_length": float(_longest_token_length(text)),
    }
    return feats


def vectorize(url: str) -> List[float]:
    """Return the feature values of `url` in FEATURE_NAMES order."""
    feats = extract_features(url)
    return [feats[name] for name in FEATURE_NAMES]


def vectorize_many(urls) -> List[List[float]]:
    """Vectorize an iterable of URL strings (pure, deterministic)."""
    return [vectorize(u) for u in urls]
