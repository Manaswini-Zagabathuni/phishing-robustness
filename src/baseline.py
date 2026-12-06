"""Traditional baseline classifiers over deterministic URL-string features.

Models operate only on the numeric feature vectors from features.py; they never
see or store raw URLs, and nothing here touches the network.

scikit-learn is imported lazily (inside the factory) so this module and the
stdlib-only core can be imported/compiled without scikit-learn installed. The
CLI (train.py) requires scikit-learn at run time (see requirements.txt).

Determinism: every model is given a fixed `random_state`; tree models use
`n_jobs=1` so fit order and timing are reproducible.
"""

from __future__ import annotations

from typing import Dict

SUPPORTED_MODELS = ("logistic_regression", "random_forest")


def build_model(name: str, seed: int = 42, params: Dict = None):
    """Return an unfitted scikit-learn estimator for `name`.

    - logistic_regression: StandardScaler + LogisticRegression in a Pipeline
      (scaling matters because the features have very different magnitudes).
    - random_forest: RandomForestClassifier (no scaling needed).
    """
    params = dict(params or {})
    if name == "logistic_regression":
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import Pipeline
        from sklearn.preprocessing import StandardScaler
        clf = LogisticRegression(
            random_state=seed,
            max_iter=params.pop("max_iter", 1000),
            class_weight=params.pop("class_weight", None),
            **params,
        )
        return Pipeline([("scaler", StandardScaler()), ("clf", clf)])
    if name == "random_forest":
        from sklearn.ensemble import RandomForestClassifier
        return RandomForestClassifier(
            random_state=seed,
            n_jobs=1,  # deterministic fit/timing
            n_estimators=params.pop("n_estimators", 300),
            max_depth=params.pop("max_depth", None),
            class_weight=params.pop("class_weight", None),
            **params,
        )
    raise ValueError(f"unsupported model {name!r}; choose from {SUPPORTED_MODELS}")


def predict_scores(model, X):
    """Return positive-class scores in [0,1] for ROC-AUC / thresholding.

    Uses predict_proba when available, else decision_function passed through a
    logistic squashing for a monotonic score.
    """
    if hasattr(model, "predict_proba"):
        return [row[1] for row in model.predict_proba(X)]
    import math
    scores = model.decision_function(X)
    return [1.0 / (1.0 + math.exp(-s)) for s in scores]
