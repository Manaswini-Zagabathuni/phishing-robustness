"""Stage 1: load, validate, and split a local dataset of labeled URL strings.

STUB — not implemented yet. Functions raise NotImplementedError so nothing can
be mistaken for working code or produce fabricated results.

Offline/defensive contract: this module only reads local files. It must never
visit, resolve, or execute any URL. URLs are inert strings.
"""

from __future__ import annotations


def load_labeled_urls(data_path: str, url_column: str, label_column: str):
    """Load a local file of labeled URL strings into an in-memory table.

    Intended behavior (Stage 1, not yet built):
      - read `data_path` from the local filesystem only;
      - keep `url` as text and `label` as an integer (1=phishing, 0=benign);
      - return the data plus the file's SHA-256 for the run log.
    """
    raise NotImplementedError("Stage 1 data loading is not implemented yet.")


def validate(records) -> None:
    """Validate schema and labels (e.g. required columns, label domain {0,1}).

    STUB — not implemented yet.
    """
    raise NotImplementedError("Stage 1 validation is not implemented yet.")


def train_test_split(records, test_size: float, seed: int):
    """Deterministically split records into train/test given a fixed seed.

    STUB — not implemented yet.
    """
    raise NotImplementedError("Stage 1 splitting is not implemented yet.")
