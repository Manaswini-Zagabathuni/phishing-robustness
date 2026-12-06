"""Offline Public Suffix List (PSL) handling. Standard library only.

Loads a LOCAL PSL snapshot and computes the registered domain (eTLD+1) of a
host by pure string matching against that snapshot. This module NEVER performs
any network, DNS, HTTP, or WHOIS request and NEVER downloads the list. If the
configured snapshot file is missing, loading fails clearly (PSLSnapshotMissing).

Host strings are treated as inert text. See ../docs/ethics-and-scope.md.

Implements the matching rules described at https://publicsuffix.org/list/
(exception rules, wildcards, and the implicit `*` default rule). Known
limitations are documented in ../docs/stage2-data-plan.md.
"""

from __future__ import annotations

import ipaddress
import os
from typing import Optional


class PSLSnapshotMissing(FileNotFoundError):
    """Raised when the configured PSL snapshot file does not exist."""


def normalize_host(host: Optional[str]) -> Optional[str]:
    """Lowercase, strip a trailing dot; return None for empty/None."""
    if not host:
        return None
    h = host.strip().rstrip(".").lower()
    return h or None


def is_ip_literal(host: Optional[str]) -> bool:
    """True if `host` is an IPv4 or IPv6 literal (string check only)."""
    if not host:
        return False
    if ":" in host:  # IPv6 (urlsplit.hostname strips the surrounding brackets)
        return True
    parts = host.split(".")
    if len(parts) == 4 and all(p.isdigit() and 0 <= int(p) <= 255 for p in parts):
        return True
    return False


def canonical_ip(host: str) -> str:
    """Canonical string form of an IP literal (e.g. compressed IPv6).

    Used only to build a stable grouping key for IP-literal hosts. Returns the
    input unchanged if it does not parse as an IP (should not happen when
    `is_ip_literal` is True). No lookup is performed.
    """
    try:
        return str(ipaddress.ip_address(host))
    except ValueError:
        return host


def to_idna_ascii(host: Optional[str]) -> Optional[str]:
    """Lowercased IDNA-ASCII (punycode) form of a host, for GROUPING ONLY.

    ASCII labels are kept as-is (already lowercased by `normalize_host`); only
    non-ASCII labels are punycode-encoded. Returns None for an invalid IDN (an
    empty label, or a non-ASCII label that cannot be encoded). This never
    changes the original URL string — callers keep the raw host separately.
    No network/DNS is used.
    """
    host = normalize_host(host)
    if host is None:
        return None
    out = []
    for label in host.split("."):
        if label == "":
            return None
        if label.isascii():
            out.append(label)
        else:
            try:
                out.append(label.encode("idna").decode("ascii"))
            except UnicodeError:
                return None
    return ".".join(out)


class PublicSuffixList:
    """A parsed PSL snapshot with registered-domain lookup."""

    def __init__(self, rules: set, exceptions: set):
        self._rules = rules            # set[tuple[str, ...]] (normal + wildcard)
        self._exceptions = exceptions  # set[tuple[str, ...]]

    @classmethod
    def from_text(cls, text: str) -> "PublicSuffixList":
        rules: set = set()
        exceptions: set = set()
        for raw in text.splitlines():
            line = raw.strip()
            if not line or line.startswith("//"):
                continue
            rule = line.lower()
            if rule.startswith("!"):
                exceptions.add(tuple(rule[1:].split(".")))
            else:
                rules.add(tuple(rule.split(".")))
        return cls(rules, exceptions)

    @classmethod
    def load(cls, path: str) -> "PublicSuffixList":
        if not path or not os.path.isfile(path):
            raise PSLSnapshotMissing(
                f"Public Suffix List snapshot not found at {path!r}. "
                "Supply a local snapshot file; this tool never downloads it "
                "and makes no network/DNS requests."
            )
        with open(path, "r", encoding="utf-8") as fh:
            return cls.from_text(fh.read())

    def public_suffix(self, host: Optional[str]) -> Optional[str]:
        """Return the public suffix (eTLD) of `host`, or None for IP/empty."""
        host = normalize_host(host)
        if host is None or is_ip_literal(host):
            return None
        labels = host.split(".")
        n = len(labels)

        # Exception rules take priority: suffix = rule minus its leftmost label.
        for i in range(n):
            if tuple(labels[i:]) in self._exceptions:
                return ".".join(labels[i + 1:])

        best: Optional[tuple] = None
        for i in range(n):
            cand = tuple(labels[i:])
            wild = ("*",) + cand[1:]
            if cand in self._rules or wild in self._rules:
                if best is None or len(cand) > len(best):
                    best = cand
        if best is not None:
            return ".".join(best)

        # Implicit default rule "*": the rightmost label is a public suffix.
        return labels[-1]

    def registered_domain(self, host: Optional[str]) -> Optional[str]:
        """Return the registered domain (eTLD+1), or None if there isn't one.

        None is returned for IP literals, empty hosts, and hosts that are
        themselves a public suffix (no registrable label to the left).
        """
        host = normalize_host(host)
        if host is None or is_ip_literal(host):
            return None
        ps = self.public_suffix(host)
        if ps is None:
            return None
        host_labels = host.split(".")
        ps_len = len(ps.split("."))
        if len(host_labels) <= ps_len:
            return None
        return ".".join(host_labels[-(ps_len + 1):])
