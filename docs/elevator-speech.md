# One-Minute Elevator Speech

**Robustness of ML Phishing-URL Detectors — a strictly offline, defensive study.**

> Target length: ~60 seconds (≈165 words). Delivered as a single spoken take.

---

This is a strictly offline, defensive study of how robust machine-learning
phishing-URL detectors are. Every URL is treated as an inert string — we never
visit, resolve, render, or attack anything, and we build no evasion tooling; we
only study our own models.

We prepared the authorized PhiUSIIL dataset into **domain-disjoint** train,
validation, and test splits, so no registered domain leaks across them, and
trained logistic-regression and random-forest baselines plus a conservative
URL-normalization variant. On clean data both reach an **F1 of about 0.99** — but
that reflects how lexically separable this dataset is, **not** robustness.

To measure robustness honestly, we implemented an offline evaluator that only
*consumes* a supplied clean-versus-variant benchmark and never generates variants.
We have **not run it**, because no authorized benchmark was supplied — so we make
**no robustness claim**. The one concrete next step is to supply that benchmark
and produce the first robustness numbers.
