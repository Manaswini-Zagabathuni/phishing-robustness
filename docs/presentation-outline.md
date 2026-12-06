# Oral Presentation Outline — Robustness of ML Phishing-URL Detectors

**Format:** ~12–14 minutes, 12 slides + backup. Defensive, offline framing
throughout. Every number below is from the saved URL-free summaries
(`results/20261206T004104Z/`); the robustness evaluator was **implemented but not
run** (no authorized benchmark), so **no robustness result is presented**.

> Speaker-note discipline: do **not** claim adversarial robustness; when asked
> "how robust is it?", answer "we built the measurement tool but could not run it
> without an authorized benchmark — that's the honest gap."

---

### Slide 1 — Title & one-line thesis
- **On slide:** Project title; "A strictly offline, defensive study of how stable
  phishing-URL classifiers are under cosmetic URL rewrites."
- **Speaker notes:** State the defensive framing up front: every URL is an inert
  string; we never visit, resolve, or attack anything, and we build no evasion
  tools. We study *our own* models.

### Slide 2 — The problem
- **On slide:** Phishing URLs as a delivery vector; string-only classifiers are
  fast and edge-deployable; concern = brittleness (great test scores, unstable
  decisions under small rewrites).
- **Speaker notes:** Motivate why robustness ≠ accuracy. A model can memorize
  surface patterns and still flip on a trivially rewritten URL.

### Slide 3 — Research questions
- **On slide:** RQ1 accurate leakage-controlled baselines? RQ2 does conservative
  normalization change clean-data performance? RQ3 can we build an offline
  evaluator that *consumes* (never generates) variants?
- **Speaker notes:** Flag that RQ1/RQ2 are answered with real numbers; RQ3 is
  answered as implemented infrastructure, with the empirical part still open.

### Slide 4 — Threat model
- **On slide:** Asset = string classifier; adversary rewrites URLs in label-
  preserving ways to flip phishing→benign; defender analyzes own models offline;
  out of scope = live sites, host/content features, evasion tooling.
- **Speaker notes:** Tie to Goodfellow et al. (adversarial examples) and Pierazzi
  et al. (problem-space constraints): a valid variant must still resolve to the
  resource — a constraint we attribute to the benchmark supplier, not verify.

### Slide 5 — Related work (3 anchors)
- **On slide:** Sahoo et al. survey (feature taxonomy); Arp et al. "Dos and
  Don'ts" (leakage/data-snooping → domain-disjoint splits); Sabir et al. (clean
  accuracy ≠ robustness; motivates the evaluator).
- **Speaker notes:** One sentence each. Emphasize Arp et al. shaped the *method*
  and Sabir et al. shaped the *motivation* — and that, unlike Sabir, we build no
  attack generator.

### Slide 6 — Dataset & provenance
- **On slide:** PhiUSIIL (UCI #967), CC BY 4.0; 235,795 rows; use only `URL` +
  `label`; label polarity inverted to canonical `1=phishing`; dataset + PSL
  git-ignored, pinned by SHA-256.
- **Speaker notes:** Stress authorization and reproducibility: exact hashes, a
  pinned Public Suffix List snapshot, documented label inversion (not assumed).

### Slide 7 — Domain-disjoint methodology
- **On slide:** Group by registered domain (eTLD+1 via offline PSL); IP hosts by
  canonical IP; quarantine ungroupable (693); largest-group-first balance-aware
  split. Leakage checks **passed**: domain-disjoint ✔, no exact URL overlap ✔,
  host overlap 0.
- **Speaker notes:** This is the methodological heart. Explain *why*: same-domain
  URLs across train/test leak information and inflate scores (Arp et al.). Mention
  the ordering fix that cut validation class skew from ≈2,362 to ≈30 records.

### Slide 8 — Features & models (fixed protocol)
- **On slide:** 23 deterministic lexical/structural features (FEATURE_VERSION 1),
  no PSL/host/content features; logistic regression + random forest;
  `class_weight` none, threshold 0.5, seed 42; fit on train only; **test never
  used for selection**.
- **Speaker notes:** Call out the selection discipline explicitly — it's a
  credibility point and an Arp-et-al. "don't."

### Slide 9 — Clean-data results
- **On slide (test split):**
  - LR: F1 0.99215, precision 0.99898, recall 0.98542, ROC-AUC 0.99618, FPR 0.000746
  - RF: F1 0.99544, precision 0.99798, recall 0.99291, ROC-AUC 0.99724, FPR 0.001492
- **Speaker notes:** Report plainly, then immediately add the caveat: these are
  very high because PhiUSIIL is strongly lexically separable — a dataset property,
  **not** proof of robustness.

### Slide 10 — Normalization defense
- **On slide:** Conservative identity-preserving folds (lowercase, IDNA,
  remove-dot-segments, collapse slashes, strip default port/fragment, uppercase
  %-encoding); risky folds OFF. Strings changed: train 0.70%, val 1.02%, test
  0.55%. Clean-data effect: **near-neutral** (ΔF1 ≤ ~0.0003).
- **Speaker notes:** Be honest: on clean data it neither helps nor hurts; its
  value would only appear under perturbation, which we did not measure. It is an
  experiment, not a guarantee of server-side equivalence.

### Slide 11 — Robustness evaluator: built, not run
- **On slide:** Evaluator implemented — consumes a user-supplied clean-vs-variant
  benchmark; reports consistency, flips, score drift, performance change; URL-free;
  **never generates variants**. **Not run → no robustness results** (no authorized
  benchmark).
- **Speaker notes:** This is the key honesty slide. State the gap directly and
  that closing it needs only an authorized benchmark; the models/pipeline are
  ready.

### Slide 12 — Limitations, recommendations, close
- **On slide:** Single dataset; clean-data only; no significance testing; grouping
  bounded by PSL. Next: supply benchmark → run evaluator; add temporal split +
  second dataset; report variance/CIs; compare a deep baseline under the same
  protocol.
- **Speaker notes:** End on the defensive thesis and the one concrete next step
  (authorized benchmark → first robustness numbers).

---

### Backup slides (for Q&A)
- **B1 — Split table:** train 163,673 (69,186 phish) / val 35,075 (14,813) / test
  35,052 (14,951); global phishing fraction ≈ 0.4232.
- **B2 — Ingestion:** 235,795 rows → 1,302 exact duplicates removed → 234,493
  unique; 693 quarantined (no registered domain) → 233,800 assigned.
- **B3 — Reproducibility:** seed 42, pinned dataset+PSL (SHA-256), pinned library
  versions, config hashes in every summary; raw data/artifacts git-ignored.
- **B4 — Why not just a random split?** Same-domain leakage; show domain-disjoint
  guarantee and the passed leakage checks.
- **B5 — Latency/training cost:** LR train 0.36 s (~0.0012 ms/sample); RF train
  8.12 s (~0.0108 ms/sample).

### Anticipated questions
- *"Is it robust to adversarial URLs?"* → We built the measurement tool but did
  not run it (no authorized benchmark); we make no robustness claim.
- *"Why is F1 ~0.99?"* → PhiUSIIL's lexical separability; a dataset property, not
  generalization evidence.
- *"Is normalization a defense?"* → An experimental, conservative input
  canonicalization; near-neutral on clean data; unproven under perturbation.
- *"Did you attack any site?"* → No. Everything is offline; URLs are inert
  strings; we built no evasion tooling.
