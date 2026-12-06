"""Load the data-preparation YAML config. Reads a local file only.

PyYAML is imported lazily so the stdlib-only core (load_data, split, psl) can be
used and tested without any third-party install.
"""

from __future__ import annotations

import hashlib
import os


class ConfigError(ValueError):
    pass


def file_sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_config(path: str) -> dict:
    if not os.path.isfile(path):
        raise ConfigError(f"config file not found: {path!r}")
    try:
        import yaml  # lazy; only the CLI needs it
    except ImportError as exc:  # pragma: no cover - environment dependent
        raise ConfigError(
            "PyYAML is required to read the YAML config. Install it "
            "(pip install -r requirements.txt) or pass an already-parsed dict."
        ) from exc
    with open(path, "r", encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)
    if not isinstance(cfg, dict):
        raise ConfigError("config must be a YAML mapping at the top level")
    return cfg


def require(cfg: dict, *keys):
    """Fetch a nested key path, raising ConfigError with a clear message."""
    node = cfg
    seen = []
    for k in keys:
        seen.append(k)
        if not isinstance(node, dict) or k not in node:
            raise ConfigError(f"missing required config key: {'.'.join(seen)}")
        node = node[k]
    return node
