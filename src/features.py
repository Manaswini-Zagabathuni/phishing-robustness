"""Stage 1: lexical/structural features computed from a URL string.

STUB — not implemented yet. Functions raise NotImplementedError.

Offline/defensive contract: features are derived from the URL string alone,
using only the Python standard library (e.g. urllib.parse). The URL is never
fetched, resolved, or executed. URLs are inert strings.
"""

from __future__ import annotations


def extract_features(url: str) -> dict:
    """Return a dict of string-only features for a single URL.

    Intended Stage 1 features (not yet built), all computed from the text:
      - url_length: total character count
      - num_dots: count of '.'
      - num_digits: count of digit characters
      - num_special_chars: count of non-alphanumeric characters
      - has_ip_literal_host: whether the host component is an IP literal
        (determined by parsing the string with urllib.parse, not by resolving)
    """
    raise NotImplementedError("Stage 1 feature extraction is not implemented yet.")
