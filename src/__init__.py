"""Phishing-URL detector robustness evaluation — source package.

Offline and defensive only: URLs are treated as inert strings. Nothing in this
package visits, resolves, or executes any URL or website content, and nothing
makes a network request. See docs/ethics-and-scope.md.

Implemented (offline data preparation):
  - psl.py         : offline Public Suffix List loader + registered-domain lookup
  - load_data.py   : local-file ingestion, validation, label mapping, dedup
  - split.py       : deterministic domain-disjoint, balance-aware splitting
  - config.py      : YAML config loading (PyYAML, lazy import)
  - prepare.py     : CLI runner (`python -m src.prepare --config ...`)

Implemented (offline baseline classifier):
  - features.py    : deterministic lexical/structural URL-string features
  - baseline.py    : logistic-regression & random-forest factories (scikit-learn)
  - train.py       : CLI (`python -m src.train --splits-dir ... --config ...`)

Implemented (defensive normalization):
  - normalize.py   : deterministic, configurable URL-string canonicalizer,
                     applied in train.py before featurization (not an evasion
                     generator)

Implemented (robustness evaluation):
  - evaluate.py    : CLI that scores locally-trained models on a USER-SUPPLIED
                     benchmark of clean URLs + variants and reports aggregate,
                     URL-free metrics (never generates variants)

Implemented (local demo API):
  - serve.py       : local-only (127.0.0.1) HTTP server that returns a loaded
                     model's prediction + phishing score for an inert URL
                     string; never logs/persists URLs, makes no network request
"""
