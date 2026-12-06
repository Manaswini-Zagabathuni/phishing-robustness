"""Deterministic, configurable DEFENSIVE normalization of URL *strings*.

This folds superficial, label-preserving variation (case, default ports, dot
segments, IDN form, …) toward a canonical string, so a classifier sees fewer
cosmetic differences. It is a *defensive* canonicalizer, NOT an attack/evasion
generator: it produces one canonical form per input, never adversarial variants.

Offline/defensive contract: pure string operations via the standard library and
the PSL module's string-only helpers. URLs are NEVER resolved, fetched, or
visited, and no network request is made. The caller keeps the original string
for comparison; this module returns a new string and never mutates the input.
See ../docs/ethics-and-scope.md and ../docs/defense-normalization.md.

Every option is deterministic and defaults to off unless listed in
DEFAULT_POLICY, so the policy is explicit and reproducible.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict
from urllib.parse import urlsplit, urlunsplit

from .psl import to_idna_ascii

# Conservative defaults: identity-preserving folds only. Options that can change
# how a server interprets the URL (percent-decoding, query sorting, www/slash
# stripping) default to OFF and are opt-in.
DEFAULT_POLICY: Dict[str, bool] = {
    "lowercase_scheme": True,
    "lowercase_host": True,
    "idna_ascii_host": True,          # fold IDN/homograph host forms to punycode
    "strip_default_port": True,       # :80 for http, :443 for https
    "strip_fragment": True,           # drop #fragment (not sent to servers)
    "remove_dot_segments": True,      # RFC 3986 "/a/./b/../c" -> "/a/c"
    "collapse_duplicate_slashes": True,  # "//a///b" -> "/a/b" in the PATH only
    "uppercase_percent_encoding": True,  # "%2f" -> "%2F" (case of hex digits)
    # --- opt-in; may change server interpretation; default OFF ---
    "decode_unreserved_percent_encoding": False,  # "%41" -> "A" for unreserved
    "sort_query_params": False,
    "strip_leading_www": False,
    "strip_trailing_slash": False,
}

_DEFAULT_PORTS = {"http": "80", "https": "443"}
_PCT_RE = re.compile(r"%[0-9A-Fa-f]{2}")
_UNRESERVED = set(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~"
)


@dataclass
class NormalizeResult:
    normalized: str
    changed: bool
    invalid_idn: bool = False


def _uppercase_pct(text: str) -> str:
    return _PCT_RE.sub(lambda m: m.group(0).upper(), text)


def _decode_unreserved_pct(text: str) -> str:
    def repl(m):
        ch = chr(int(m.group(0)[1:], 16))
        return ch if ch in _UNRESERVED else m.group(0).upper()
    return _PCT_RE.sub(repl, text)


def _remove_dot_segments(path: str) -> str:
    # RFC 3986 section 5.2.4, string-only (output accumulated as a string).
    inp = path
    out = ""
    while inp:
        if inp.startswith("../"):
            inp = inp[3:]
        elif inp.startswith("./"):
            inp = inp[2:]
        elif inp.startswith("/./"):
            inp = "/" + inp[3:]
        elif inp == "/.":
            inp = "/"
        elif inp.startswith("/../"):
            inp = "/" + inp[4:]
            out = out[: out.rfind("/")] if "/" in out else ""
        elif inp == "/..":
            inp = "/"
            out = out[: out.rfind("/")] if "/" in out else ""
        elif inp in (".", ".."):
            inp = ""
        else:
            start = 1 if inp.startswith("/") else 0
            slash = inp.find("/", start)
            if slash == -1:
                out += inp
                inp = ""
            else:
                out += inp[:slash]
                inp = inp[slash:]
    return out


def _collapse_slashes(path: str) -> str:
    return re.sub(r"/{2,}", "/", path)


def normalize_url(url: str, policy: Dict[str, bool] = None) -> NormalizeResult:
    """Return the canonical form of `url` under `policy` (merged over defaults).

    The original string is never mutated; `changed` reports whether the output
    differs from the input, and `invalid_idn` flags a host that could not be
    IDNA-encoded (left unchanged in that case).
    """
    pol = dict(DEFAULT_POLICY)
    if policy:
        pol.update(policy)
    original = url if url is not None else ""
    try:
        parts = urlsplit(original.strip())
    except ValueError:
        return NormalizeResult(normalized=original, changed=False)

    scheme = parts.scheme.lower() if pol["lowercase_scheme"] else parts.scheme
    host = parts.hostname or ""
    userinfo = ""
    if parts.username is not None:
        userinfo = parts.username + (f":{parts.password}" if parts.password else "") + "@"
    port = parts.port
    invalid_idn = False

    if host:
        if pol["lowercase_host"]:
            host = host.lower()
        if pol["strip_leading_www"] and host.startswith("www."):
            host = host[4:]
        if pol["idna_ascii_host"]:
            ascii_host = to_idna_ascii(host)
            if ascii_host is None:
                invalid_idn = True  # keep original host, flag it
            else:
                host = ascii_host

    port_str = ""
    if port is not None:
        if not (pol["strip_default_port"] and _DEFAULT_PORTS.get(scheme) == str(port)):
            port_str = f":{port}"
    netloc = f"{userinfo}{host}{port_str}" if (host or userinfo) else parts.netloc

    path = parts.path
    if pol["remove_dot_segments"] and path:
        path = _remove_dot_segments(path)
    if pol["collapse_duplicate_slashes"] and path:
        path = _collapse_slashes(path)
    if pol["strip_trailing_slash"] and path.endswith("/") and path != "/":
        path = path.rstrip("/")

    query = parts.query
    if pol["sort_query_params"] and query:
        pairs = [p for p in query.split("&") if p]
        query = "&".join(sorted(pairs))

    fragment = "" if pol["strip_fragment"] else parts.fragment

    # Percent-encoding normalization across path+query (fragment dropped/kept above).
    if pol["decode_unreserved_percent_encoding"]:
        path, query = _decode_unreserved_pct(path), _decode_unreserved_pct(query)
    elif pol["uppercase_percent_encoding"]:
        path, query = _uppercase_pct(path), _uppercase_pct(query)

    normalized = urlunsplit((scheme, netloc, path, query, fragment))
    return NormalizeResult(normalized=normalized, changed=(normalized != original),
                           invalid_idn=invalid_idn)
