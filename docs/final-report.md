# Evaluating the Robustness of Machine-Learning Phishing-URL Detectors

**A defensive, offline course project.**

> **Scope note.** This report describes work that was actually run. All metrics
> quoted here are copied from the saved, URL-free summaries under the
> git-ignored `results/` tree (`results/20261206T004104Z/summary.json`,
> `baseline_metrics.json`, and `defense/baseline_metrics.json`). No raw dataset
> URL values or sample identifiers appear anywhere in this document. The
> robustness evaluator is **implemented but was not run**, because no authorized
> clean-vs-variant benchmark was supplied; consequently **no robustness or
> adversarial-robustness result is reported or claimed**.

---

## 1. Problem statement

Phishing URLs are a persistent delivery vector for credential theft and malware.
Machine-learning (ML) classifiers that score a URL *string* — without visiting
the page — are attractive because they are fast, cheap, and deployable at the
network edge. A recurring concern, however, is **brittleness**: a classifier may
score very well on a held-out test set yet change its decision under small,
meaning-preserving rewrites of the URL string (e.g. case changes, redundant path
segments, added default ports). This project builds a reproducible, **strictly
offline and defensive** pipeline to (a) train baseline phishing-URL classifiers
on an authorized dataset and (b) provide the machinery to measure how stable
their decisions are under a *user-supplied* set of URL variants — never to
generate attacks or target live services.

Every URL is treated as an **inert string**. The code never visits, fetches,
resolves (DNS), or executes any URL or page, and it builds no URL-evasion or
attack tooling. These constraints are detailed in §10 and in
[`ethics-and-scope.md`](ethics-and-scope.md), and are enforced throughout the code
(standard-library URL parsing only; no network imports in the core modules).

## 2. Research questions

- **RQ1.** Can simple, deterministic lexical/structural features of a URL string
  support accurate baseline classifiers (logistic regression, random forest) on
  an authorized dataset under a leakage-controlled evaluation protocol?
- **RQ2.** Does a conservative, identity-preserving **defensive URL
  normalization** step — applied before feature extraction — change clean-data
  performance relative to a raw-string baseline?
- **RQ3.** (Design/infrastructure.) Can we build an offline evaluator that
  measures decision stability on a *supplied* clean-vs-variant benchmark, with
  URL-free reporting, without ever generating variants?

RQ1 and RQ2 are answered empirically below. RQ3 is answered at the level of
**implemented, tested-by-construction infrastructure**; the empirical robustness
question it is designed to answer remains open because no benchmark was
supplied (see §9, §12).

## 3. Literature review

Research on URL-string classification spans classic lexical-feature methods,
deep representation learning, dataset/leakage methodology, and — most relevant
to this project — robustness under adversarial or cosmetic perturbation. About a
dozen works frame the design here; three are discussed in detail.

### 3.1 Papers discussed in detail

**(a) Sahoo, Liu & Hoi (2017/2019), *Malicious URL Detection using Machine
Learning: A Survey*.** This survey organizes the field by feature
representation (lexical, host-based, content-based) and learning algorithm, and
argues that blacklists cannot be exhaustive — newly minted URLs slip through —
which motivates learned detectors. It is the backbone reference for this
project's feature taxonomy: our 23 features (§6) are deliberately restricted to
the *lexical/structural* family the survey describes as cheap, offline, and
content-free, avoiding host- and content-based features that would require
network access and violate the offline contract. The survey also catalogs open
problems — concept drift, adversarial manipulation, and evaluation design —
which map directly onto this project's robustness motivation.

**(b) Arp, Quiring, Pendlebury, Warnecke, Pierazzi, Wressnegger, Cavallaro &
Rieck (2022), *Dos and Don'ts of Machine Learning in Computer Security* (USENIX
Security).** The authors review 30 top-tier security-ML papers and identify ten
recurring *pitfalls*, several of which directly shaped this project's
methodology. In particular, **"data snooping"** and **"spurious correlations /
sampling bias"** warn that naive random splits leak information when multiple
samples share an entity (here, a registered domain), inflating reported
performance. Their recommendations justify our **domain-disjoint splitting**
(§5): no registered domain may appear in more than one split, so a model cannot
memorize a domain in training and be rewarded for recognizing it in test. We
also follow their guidance to fix model/threshold choices *before* seeing test
data and to report the protocol transparently.

**(c) Sabir, Babar, Gaire & Abuadbba (2022), *Reliability and Robustness
analysis of Machine Learning based Phishing URL Detectors* (IEEE TDSC; DOI
10.1109/TDSC.2022.3218043).** This is the project's closest motivating work. The
authors reproduce ~50 ML phishing-URL detectors and probe them with an
adversarial URL generator (URLBUG), reporting that many high-accuracy detectors
degrade substantially under syntactically valid, cheaply registerable URL
variants, and that adversarial training offers only limited improvement. Two
lessons are inherited here: (1) **clean-data accuracy is a weak predictor of
robustness**, which is why this report refuses to infer robustness from the
§8 results; and (2) a robustness study needs an explicit, auditable variant
set. Crucially, our project **does not** build an attack generator like URLBUG —
it only *consumes* a benchmark that a user supplies — so it stays on the
defensive side of that line while using the same evaluation vocabulary
(consistency, performance change, score drift).

### 3.2 Additional relevant works

- **Garera, Provos, Chew & Rubin (2007), *A Framework for Detection and
  Measurement of Phishing Attacks* (ACM WORM).** Early work establishing that
  URL structure alone carries strong phishing signal.
- **Ma, Saul, Savage & Voelker (2009), *Beyond Blacklists: Learning to Detect
  Malicious Web Sites from Suspicious URLs* (ACM KDD).** Canonical demonstration
  that lexical + host features generalize beyond blacklists; a touchstone for
  URL-feature classifiers.
- **Blum, Wardman, Solorio & Warner (2010), *Lexical Feature Based Phishing URL
  Detection Using Online Learning* (ACM AISec).** Shows lexical-only features are
  competitive and cheap — the design lineage of our content-free feature set.
- **Verma & Dyer (2015), *On the Character of Phishing URLs: Accurate and Robust
  Statistical Learning Classifiers* (ACM CODASPY, pp. 111–122).** Studies
  character-level statistical features and explicitly discusses *robustness* of
  URL classifiers, an early signal that robustness ≠ accuracy.
- **Marchal, Saari, Singh & Asokan (2016), *Know Your Phish: Novel Techniques for
  Detecting Phishing Sites and Their Targets* (IEEE ICDCS, pp. 323–333).**
  Minimal-training, language-independent detection designed to resist adaptive
  attacks — a robustness-aware design precedent.
- **Le, Pham, Sahoo & Hoi (2018), *URLNet: Learning a URL Representation with
  Deep Learning for Malicious URL Detection* (arXiv:1802.03162).** Character- and
  word-level CNNs over the raw URL; included as the deep-learning alternative our
  deliberately simple baselines are contrasted against.
- **Prasad & Chandra (2024), *PhiUSIIL: A diverse security profile empowered
  phishing URL detection framework based on similarity index and incremental
  learning* (Computers & Security; DOI 10.1016/j.cose.2023.103545).** The source
  publication for the dataset used here (§4).
- **Goodfellow, Shlens & Szegedy (2015), *Explaining and Harnessing Adversarial
  Examples* (ICLR; arXiv:1412.6572).** Foundational framing of adversarial
  perturbations; provides the general threat-model vocabulary for §4.
- **Pierazzi, Pendlebury, Cortellazzi & Cavallaro (2020), *Intriguing Properties
  of Adversarial ML Attacks in the Problem Space* (IEEE S&P).** Distinguishes
  feature-space from problem-space perturbations — relevant because a
  "label-preserving URL rewrite" is a problem-space constraint our evaluator
  assumes the benchmark supplier has honored.
- **Le Pochat, Van Goethem, Tajalizadehkhoob, Korczyński & Joosen (2019),
  *Tranco: A Research-Oriented Top Sites Ranking Hardened Against Manipulation*
  (NDSS).** Considered as an optional benign-domain reference; not used, because
  its redistribution terms were unresolved (see [`../data/README.md`](../data/README.md)).

## 4. Threat model

- **Asset.** An ML phishing-URL classifier that scores a URL string and emits a
  phishing probability and a class decision at a fixed threshold.
- **Adversary goal.** Cause a *misclassification* — most dangerously, a phishing
  URL scored as benign (a flip to benign) — by rewriting the URL string in ways
  that **preserve the resource it points to** for a human/browser (cosmetic or
  canonicalization-level changes), while changing the string the classifier sees.
- **Adversary capability (assumed, not exercised here).** Produce label-
  preserving string variants of a URL. This project does **not** model or build
  such capability; it assumes variants arrive in a user-supplied benchmark.
- **Defender position.** We analyze **our own** models offline. We never probe a
  deployed/third-party service, never generate variants, and never contact any
  host. The defensive normalization step (§7) is a candidate mitigation that
  canonicalizes some cosmetic differences before featurization.
- **Out of scope.** Network/host/content features, live-site interaction,
  evasion-tool construction, and any claim about real-world attacker success.

This mirrors the adversarial-examples framing of Goodfellow et al. (2015) and the
problem-space constraints of Pierazzi et al. (2020): a valid URL variant is a
*problem-space* object subject to the real constraint that it must still resolve
to the intended resource — a constraint our pipeline cannot verify and therefore
attributes to the benchmark supplier.

## 5. Dataset and domain-disjoint methodology

### 5.1 Dataset and provenance

- **Dataset.** PhiUSIIL Phishing URL Dataset, UCI Machine Learning Repository
  #967 (Prasad & Chandra, 2024), obtained from the official UCI archive and used
  under **CC BY 4.0**. Full provenance, checksums, and license are recorded in
  [`../data/README.md`](../data/README.md); the dataset itself is git-ignored.
- **Integrity.** `data/urls.csv` SHA-256
  `a236549c…d7d06d1c6`; 235,795 rows × 56 columns. Only the `URL` and `label`
  columns are used — the dataset's page-derived engineered features are ignored,
  consistent with the offline, string-only contract.
- **Label polarity.** The source documents `1 = legitimate, 0 = phishing`, the
  **opposite** of this project's canonical `1 = phishing, 0 = benign`. The prep
  config inverts it explicitly (`{"0": 1, "1": 0}`), and the inversion is
  recorded, not assumed.
- **Public Suffix List.** A pinned, offline PSL snapshot is used for
  registered-domain extraction: `publicsuffix.org` VERSION
  `2026-12-05_07-17-00_UTC`, COMMIT `6337af6d…552fd` (git-ignored; hash recorded
  in `../data/README.md`).

### 5.2 Ingestion and cleaning (from `summary.json`)

- Total rows: **235,795**; valid rows: **235,795**; malformed dropped: **0**;
  unmapped labels dropped: **0**.
- Exact-duplicate (normalized-URL) rows removed: **1,302** → **234,493** unique.
- Canonical class counts after dedup: **benign (0) = 134,850**, **phishing (1) =
  99,643**.

### 5.3 Grouping and domain-disjoint splitting

To avoid the leakage pitfall emphasized by Arp et al. (2022), URLs are grouped by
**registered domain** (eTLD+1 via the offline PSL), with IP-literal hosts grouped
by **canonical IP**; hosts with no registered domain or invalid IDNA are
**quarantined** (excluded from splits, counted, never guessed). A deterministic,
seed-derived, **largest-group-first** greedy assignment places whole groups to
approach both the target split sizes (70/15/15) and the global class balance,
subject to a soft size-tolerance cap. The assignment is a heuristic — exact
balance is **not** guaranteed because whole domains are atomic.

- Grouping keys (groups): **197,288**; quarantined records (no registered
  domain): **693**; records assigned to splits: **233,800**.
- **Hard leakage checks passed:** `domain_disjoint = true`,
  `no_exact_url_overlap = true`; cross-split host overlap = 0 / 0 / 0.

**Achieved splits** (benign / phishing):

| split | size | benign (0) | phishing (1) | phishing frac |
|---|---|---|---|---|
| train | 163,673 | 94,487 | 69,186 | 0.4227 |
| validation | 35,075 | 20,262 | 14,813 | 0.4223 |
| test | 35,052 | 20,101 | 14,951 | 0.4265 |

Global assigned phishing fraction ≈ 0.4232; per-split class deviations from the
balance target are small (largest ≈ 127 records, in test). An earlier assignment
order produced a badly class-skewed validation split (phishing fraction ≈ 0.495);
switching to largest-group-first visitation reduced the validation class
deviation from ≈ 2,362 records to ≈ 30 (documented in the split summary).

### 5.4 Limitations of registered-domain identification

Registered-domain extraction is only as good as the pinned PSL snapshot: private
suffixes added/removed after the snapshot date, unusual multi-label public
suffixes, and IDNA edge cases can misgroup a host. IP-literal hosts are grouped
by canonical IP, which merges distinct virtual hosts sharing an address. These
are documented sources of grouping error, not correctness guarantees.

## 6. Features and models

### 6.1 Features (`FEATURE_VERSION = 1`, 23 deterministic features)

Lexical/structural only, computed from the URL string via the Python standard
library; **no PSL-derived features** enter the model, and no network/content
features exist: `url_length, scheme_is_https, host_length, path_length,
query_length, fragment_length, num_dots, num_hyphens, num_underscores,
num_slashes, num_digits, num_special_chars, digit_ratio, num_host_labels,
tld_length, has_ip_literal_host, has_at_symbol, has_punycode_label, has_port,
num_query_params, num_path_segments, num_percent_encodings, longest_token_length`.

### 6.2 Models and fixed protocol

- **Logistic regression** = `StandardScaler` → `LogisticRegression`; **random
  forest** = scikit-learn `RandomForestClassifier` (`n_jobs=1`). Library:
  scikit-learn 1.5.2, numpy 1.26.4, joblib 1.4.2 (Python 3.9).
- **Fixed baseline defaults:** `class_weight` = none for both models; decision
  **threshold = 0.5**; `seed = 42`. `class_weight=balanced` is documented only as
  a *possible later comparison*, not part of the primary baseline.
- **Selection discipline:** models fit on the **training split only**; validation
  is for any model/threshold inspection; **test is reported once and never used
  for selection**.

## 7. Normalization defense

A separate config (`configs/defense.yaml`) enables a deterministic, conservative,
**identity-preserving** normalization applied to the URL string *before*
featurization. It is pure string folding — it never resolves, fetches, or
visits anything — and is explicitly **not** a URL-evasion transformation.

- **Folds ON:** lowercase scheme, lowercase host, IDNA-ASCII host, remove
  dot-segments (RFC 3986), collapse duplicate slashes, strip default port, strip
  fragment, uppercase percent-encoding.
- **Folds OFF (semantics-changing or risky):** strip leading `www`, strip
  trailing slash, sort query parameters, decode unreserved percent-encodings.

The raw baseline (`baseline.yaml`) sets `normalization.enabled: false`; the two
runs share the **same split, seed, and models** so they are directly comparable.
Normalization is applied only at train/serve time — data preparation and
deduplication preserve the original strings.

**Strings changed under normalization (URL-free counts):** train **1,146 /
163,673** (0.70%), validation **358 / 35,075** (1.02%), test **193 / 35,052**
(0.55%); invalid-IDN = 0 on every split.

> This defense is **experimental**. Canonicalizing the classifier's input is not
> a guarantee that a real server would treat the original and normalized URLs
> identically, and on clean data it is near-neutral (§8). Its value, if any,
> would show only under perturbation — which was not evaluated.

## 8. Results (clean data only)

All numbers below are the saved test-split metrics; validation is comparable
(within ~0.001 on every cell) and was used only for inspection.

### 8.1 Raw baseline (normalization off), test split

| model | precision | recall | F1 | ROC-AUC | FPR | train time | latency/sample |
|---|---|---|---|---|---|---|---|
| logistic regression | 0.99898 | 0.98542 | 0.99215 | 0.99618 | 0.000746 | 0.36 s | ~0.0012 ms |
| random forest | 0.99798 | 0.99291 | 0.99544 | 0.99724 | 0.001492 | 8.12 s | ~0.0108 ms |

### 8.2 Normalization defense (normalization on), test split

| model | precision | recall | F1 | ROC-AUC | FPR |
|---|---|---|---|---|---|
| logistic regression | 0.99898 | 0.98535 | 0.99212 | 0.99615 | 0.000746 |
| random forest | 0.99805 | 0.99304 | 0.99554 | 0.99718 | 0.001443 |

### 8.3 Reading the results

- Both baselines reach **F1 ≈ 0.99** on clean data, with very low false-positive
  rates (≤ ~0.15%). Random forest edges logistic regression on recall/F1; neither
  was selected using these test numbers.
- The normalization defense is **essentially neutral on clean data**: every F1
  delta is ≤ ~0.0003, and random-forest *validation* confusion is identical to
  the raw run. This is expected — only ~0.5–1% of strings changed, and the folds
  barely move the lexical features.
- **Honest caveat.** These very high scores reflect the strong lexical
  separability of PhiUSIIL, a known property of this dataset — **not** evidence of
  real-world robustness. Per Sabir et al. (2022), clean-data accuracy is a weak
  predictor of behavior under perturbation.

## 9. Robustness evaluation status

The offline robustness evaluator (`src/evaluate.py`, documented in
[`robustness-eval.md`](robustness-eval.md)) is **implemented**: it loads the
trained artifacts, applies the matching feature/normalization pipeline, consumes
a **user-supplied** clean-vs-variant benchmark, and reports URL-free aggregates —
clean/variant precision/recall/F1/FPR and their change, prediction consistency
(class-match rate and flip counts), and phishing-score drift (mean absolute and
mean signed change). It runs in a consistency-only mode when labels are absent,
and it **never generates, optimizes, or searches for variants**.

It was **not run**, because **no authorized benchmark** (`data/robustness_benchmark.csv`)
was supplied. Therefore **no robustness metrics exist**, and this project makes
**no claim of adversarial robustness**. Producing such results requires only that
an authorized benchmark be placed locally (schema in `robustness-eval.md`); the
models and pipeline are ready.

## 10. Ethics, scope, and responsible use

This is a **defensive, educational** course project. The guardrails below bind
both the code and anyone running it; they are stated in full in
[`ethics-and-scope.md`](ethics-and-scope.md) and were applied throughout.

- **Authorization.** Only authorized data is used. The dataset (PhiUSIIL, UCI
  #967, CC BY 4.0) was **selected by the project owner for this self-directed
  course project and used under UCI's CC BY 4.0 terms**; **no separate instructor
  approval is claimed** (provenance and license in
  [`../data/README.md`](../data/README.md)).
- **URLs are inert strings.** Every URL is loaded from a local file and
  manipulated as text only. The code performs **no** network activity on URLs or
  hosts — no visiting, fetching, DNS resolution, WHOIS, ping, or screenshotting —
  and **no** rendering or execution of page content.
- **Own models only.** Any perturbation analysis runs against *our own* models on
  authorized data. The project does not target, probe, or build techniques to
  evade deployed or third-party detectors, and it builds **no** URL-variant
  generator or other attack tooling.
- **No fabricated results.** Every number in this report is produced by code that
  was actually run and written to the URL-free results log by that code; none is
  hand-edited. Where an experiment was not run — robustness (§9) — the report says
  so and claims nothing.
- **Out of scope.** Live-site interaction or reconnaissance; generating phishing
  content or lures; tooling to bypass real anti-phishing products; and collecting
  or distributing data we are not authorized to handle.

**Rationale.** Understanding a detector's weaknesses is a precondition for
strengthening defenses. Measuring decision stability under label-preserving,
string-level changes is a diagnostic; keeping everything offline and model-local
ensures the work cannot function as, or be repurposed into, an operational attack
tool.

## 11. Reproducibility

Deterministic throughout: fixed `seed = 42`, pinned dataset and PSL snapshot
(both recorded by SHA-256), pinned library versions, and config hashes embedded
in every summary. Commands:

```bash
python -m src.prepare --config configs/data_prep.yaml
python -m src.train   --splits-dir results/<run_id> --config configs/baseline.yaml
python -m src.train   --splits-dir results/<run_id> --config configs/defense.yaml \
                      --output-dir results/<run_id>/defense
# robustness (only when an authorized benchmark exists):
python -m src.evaluate --benchmark data/robustness_benchmark.csv \
                      --models-dir results/<run_id>/models --config configs/baseline.yaml \
                      --out results/<run_id>
```

Raw data, the PSL snapshot, and all URL-bearing split manifests and model
artifacts are **git-ignored**; only code, configs, schemas, and URL-free
summaries are tracked.

## 12. Limitations

- **Single dataset.** Results come from PhiUSIIL alone; its high separability may
  not transfer to other collections or to live traffic.
- **Clean-data only.** No robustness, drift, or temporal-generalization result
  exists; the robustness question (the project's motivation) is unanswered
  pending a benchmark.
- **No significance testing.** Point metrics only; no confidence intervals or
  repeated-seed variance.
- **Grouping imperfection.** Domain-disjointness is only as accurate as the PSL
  snapshot and the IP-grouping heuristic (§5.4).
- **Defense is experimental.** Input canonicalization does not guarantee
  server-side URL equivalence and is near-neutral on clean data.
- **Lexical features only.** By design (offline), no host/content signal is used,
  which both bounds accuracy claims and limits the feature-space an attacker
  would need to perturb.

## 13. Recommendations and future work

1. **Supply an authorized clean-vs-variant benchmark** and run the evaluator to
   obtain the first robustness numbers (consistency, flips, score drift,
   performance change) — the single highest-value next step.
2. **Add a temporal/holdout split** and a second dataset to test generalization
   and concept drift, following Arp et al. (2022).
3. **Report variance** across seeds and **confidence intervals** on the headline
   metrics.
4. **Evaluate `class_weight=balanced`** as a documented comparison, keeping it
   out of the primary baseline.
5. **Compare against a deep baseline** (e.g. a URLNet-style character CNN) under
   the *same* leakage-controlled protocol, to see whether representation choice
   changes robustness, not just clean accuracy.
6. **Study the defense under perturbation**, since its clean-data neutrality says
   nothing about whether canonicalization closes cosmetic evasion gaps.

## 14. Conclusion

This project delivers a reproducible, strictly offline and defensive pipeline for
phishing-URL detection, and it sets up — without overclaiming — a robustness
evaluation. On the authorized PhiUSIIL dataset, under a leakage-controlled,
**domain-disjoint** protocol, deterministic lexical/structural features with
logistic-regression and random-forest baselines reach **F1 ≈ 0.99** on clean test
data (RQ1), and a conservative, identity-preserving normalization step is
**near-neutral on clean data** (RQ2). These clean-data numbers reflect the strong
lexical separability of this dataset and are **not** evidence of robustness.

The offline evaluator that would answer RQ3 empirically is **implemented but was
not run**, because no authorized clean-vs-variant benchmark was supplied;
consequently this report makes **no robustness or adversarial-robustness claim**.
The single highest-value next step is to supply such a benchmark and run the
evaluator to obtain the first robustness measurements. The contribution here is
therefore methodological and infrastructural: an honest, leakage-controlled
baseline together with a ready, URL-free, consume-only robustness harness — with a
clear line drawn between what was measured and what remains open.

## References

1. D. Arp, E. Quiring, F. Pendlebury, A. Warnecke, F. Pierazzi, C. Wressnegger,
   L. Cavallaro, and K. Rieck. "Dos and Don'ts of Machine Learning in Computer
   Security." *31st USENIX Security Symposium*, 2022, pp. 3971–3988. arXiv:2010.09470.
2. A. Blum, B. Wardman, T. Solorio, and G. Warner. "Lexical Feature Based
   Phishing URL Detection Using Online Learning." *ACM Workshop on Artificial
   Intelligence and Security (AISec)*, 2010.
3. S. Garera, N. Provos, M. Chew, and A. D. Rubin. "A Framework for Detection and
   Measurement of Phishing Attacks." *ACM Workshop on Recurring Malcode (WORM)*,
   2007, pp. 1–8.
4. I. J. Goodfellow, J. Shlens, and C. Szegedy. "Explaining and Harnessing
   Adversarial Examples." *ICLR*, 2015. arXiv:1412.6572.
5. H. Le, Q. Pham, D. Sahoo, and S. C. H. Hoi. "URLNet: Learning a URL
   Representation with Deep Learning for Malicious URL Detection." 2018.
   arXiv:1802.03162.
6. J. Ma, L. K. Saul, S. Savage, and G. M. Voelker. "Beyond Blacklists: Learning
   to Detect Malicious Web Sites from Suspicious URLs." *ACM SIGKDD (KDD)*, 2009,
   pp. 1245–1254.
7. S. Marchal, K. Saari, N. Singh, and N. Asokan. "Know Your Phish: Novel
   Techniques for Detecting Phishing Sites and Their Targets." *IEEE ICDCS*, 2016,
   pp. 323–333. DOI 10.1109/ICDCS.2016.10.
8. F. Pierazzi, F. Pendlebury, J. Cortellazzi, and L. Cavallaro. "Intriguing
   Properties of Adversarial ML Attacks in the Problem Space." *IEEE Symposium on
   Security and Privacy (S&P)*, 2020.
9. A. Prasad and S. Chandra. "PhiUSIIL: A diverse security profile empowered
   phishing URL detection framework based on similarity index and incremental
   learning." *Computers & Security*, 2024. DOI 10.1016/j.cose.2023.103545.
   (Dataset: UCI Machine Learning Repository #967.)
10. V. Le Pochat, T. Van Goethem, S. Tajalizadehkhoob, M. Korczyński, and
    W. Joosen. "Tranco: A Research-Oriented Top Sites Ranking Hardened Against
    Manipulation." *NDSS*, 2019.
11. B. Sabir, M. A. Babar, R. Gaire, and A. Abuadbba. "Reliability and Robustness
    analysis of Machine Learning based Phishing URL Detectors." *IEEE
    Transactions on Dependable and Secure Computing*, 2022. DOI
    10.1109/TDSC.2022.3218043. arXiv:2005.08454.
12. D. Sahoo, C. Liu, and S. C. H. Hoi. "Malicious URL Detection using Machine
    Learning: A Survey." 2017 (rev. 2019). arXiv:1701.07179.
13. R. M. Verma and K. Dyer. "On the Character of Phishing URLs: Accurate and
    Robust Statistical Learning Classifiers." *ACM CODASPY*, 2015, pp. 111–122.
14. Mozilla Foundation. "Public Suffix List." https://publicsuffix.org/ (offline
    snapshot pinned; see `../data/README.md`).
