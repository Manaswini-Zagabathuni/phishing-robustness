# Data

Raw datasets live in this folder but are **not committed** (see
[`../.gitignore`](../.gitignore)). Only this documentation is tracked.
**Derived artifacts that embed URLs (e.g. split manifests) also stay out of
Git** — commit only the deterministic recipe and summary statistics (see
[`../docs/stage2-data-plan.md`](../docs/stage2-data-plan.md)).

> **Milestone note.** "Stage 2" here is the project's **planning milestone**
> (dataset research + experimental design). It is *not* the same as the numbered
> research/implementation stages in the root [`../README.md`](../README.md)
> roadmap, which are unchanged. No data is downloaded and no code runs at this
> milestone.

## Authorization (recorded for the dataset in use)

- **Name / version:** PhiUSIIL Phishing URL Dataset — UCI Machine Learning
  Repository #967 (file dated 2024-03-04).
- **Source (dataset page, not samples):**
  https://archive.ics.uci.edu/dataset/967/phiusiil+phishing+url+dataset
  (downloaded from the official static archive on that page:
  `static/public/967/phiusiil+phishing+url+dataset.zip`). No mirror or
  dataset-fetching service was used.
- **License / terms:** Creative Commons Attribution 4.0 International (CC BY 4.0),
  as stated on the UCI dataset page. Citation: Prasad, A. & Chandra, S. (2024),
  *PhiUSIIL Phishing URL (Website)*, UCI ML Repository,
  https://doi.org/10.1016/j.cose.2023.103545.
- **Authorization basis:** Selected by the project owner for their self-directed
  course project and used under UCI's CC BY 4.0 terms. No separate instructor
  approval is claimed.
- **Date obtained:** 2026-12-05.

### Integrity & contents (recorded, URL-free)

- **Downloaded archive SHA-256:**
  `0a639fd03aea6308c5b1c10c92aa23c2ce1505447a9137271865cd0badc9a59a`
  (`phiusiil+phishing+url+dataset.zip`).
- **`data/urls.csv` SHA-256:**
  `a236549cd369cd80bd478ff8e1779cbf44c58d5c3f79f7a51a1adbed7d06d1c6`.
- **Rows:** 235,795 data rows; **columns:** 56 (includes `URL` and `label`).
- **Raw label counts:** `0` → 100,945, `1` → 134,850.
- **Label polarity (source):** per the UCI page, **`1` = legitimate, `0` =
  phishing** — the *opposite* of this project's canonical `1 = phishing`. The
  prep step must map raw `0 → 1` and `1 → 0` (set `labels.mapping` accordingly).
- **Column-name note:** the URL column is `URL` (capitalized); set
  `input.url_column: URL` in `configs/data_prep.yaml` before preparation.
- No URL values or sample rows are recorded here, and the file stays out of Git.

### Public Suffix List snapshot (for registered-domain grouping)

The offline registered-domain (eTLD+1) grouping uses a **local** Public Suffix
List snapshot. It is git-ignored and never fetched at run time.

- **Source:** https://publicsuffix.org/list/public_suffix_list.dat (the official
  canonical URL; no mirror or VCS site was used).
- **Local path:** `data/psl/public_suffix_list.dat` (git-ignored).
- **VERSION (from file header):** `2026-12-05_07-17-00_UTC`.
- **COMMIT (from file header):** `6337af6d6145cc2cc6fb0c4b85bd51c56ce552fd`.
- **SHA-256:**
  `52f427def95a38769d6ecae0e3c5f3fd096b2d64a980b4fce03504150b24ca38`.
- **Size:** 349,664 bytes.
- **Date obtained:** 2026-12-05.
- **License:** the list is distributed under the Mozilla Public License v2.0
  (stated in the file header).
- **Pinned in config:** `registered_domain.psl_snapshot_id` in
  `configs/data_prep.yaml` is set to the exact VERSION and COMMIT above.

> URLs inside a dataset are inert strings. Do not visit, resolve, or execute any
> of them (see [`../docs/ethics-and-scope.md`](../docs/ethics-and-scope.md)).

## Label convention (project-wide)

This project uses **`1 = phishing`, `0 = benign/legitimate`** (matching
[`../configs/stage1.yaml`](../configs/stage1.yaml) and the Stage 1 loader).

Any source that uses a different polarity must be **re-mapped on ingest, and the
re-mapping recorded**. For example, the PhiUSIIL candidate below documents
`1 = legitimate, 0 = phishing` on its page — the *opposite* convention — so its
labels would be inverted during preparation. This inversion is a documented data
step, not an assumption about the data's contents.

## Candidate datasets (under review — none confirmed for use)

The following were researched from each dataset's own description page only. No
dataset was downloaded, and no URL inside any dataset was visited or resolved.
Items marked **UNRESOLVED** were not verifiable from the page and must be
confirmed before the dataset is used.

### Recommended primary candidate (pending your confirmation)

**PhiUSIIL Phishing URL Dataset** — UCI Machine Learning Repository #967.
- **Why recommended:** self-contained labeled set with **raw URL strings** for
  both classes, so it needs no cross-source merging (which avoids one class of
  leakage and license-mixing).
- **Source (page, not samples):**
  https://archive.ics.uci.edu/dataset/967/phiusiil+phishing+url+dataset
- **License:** Creative Commons Attribution 4.0 International (CC BY 4.0) —
  **verified on the page** (requires attribution).
- **Fields:** includes a `URL` column plus engineered features. For a
  *URL-string-only* study we would use **only** the `URL` and label columns and
  ignore features the page describes as extracted "from the source code of the
  webpage" (we never fetch pages).
- **Size / labels:** 235,795 rows (page: 134,850 legitimate / 100,945 phishing);
  page states **label 1 = legitimate, 0 = phishing** (see re-mapping note above).
- **Citation (page's string):** Prasad, A. & Chandra, S. (2024). *PhiUSIIL
  Phishing URL (Website)* [Dataset]. UCI ML Repository.
  https://doi.org/10.1016/j.cose.2023.103545
- **UNRESOLVED:**
  - **Course appropriateness / authorization** — *you* must confirm this dataset
    is acceptable for your course. Not assumed here.
  - **Exact feature list** — the page's variables table shows only 10 of the
    stated 54 features.
  - **Collection window / recency** — page says only "latest URLs."

### Benign-domain reference (optional, license unresolved)

**Tranco list** — https://tranco-list.eu/
- **Content:** a research-oriented ranking of **1,000,000 domains** (not full
  URLs) and **unlabeled**; Google Safe Browsing filtering is applied.
- **License (of the list itself): UNRESOLVED** — not stated on the page. The
  page attributes mixed-license upstream sources, including **Cloudflare Radar
  (CC BY-NC 4.0, non-commercial)** and **CrUX (CC BY-SA 4.0)**, so redistributing
  a derived list is legally fraught — another reason to keep lists out of Git.
- **Citation:** Le Pochat et al., *Tranco: A Research-Oriented Top Sites Ranking
  Hardened Against Manipulation*, NDSS 2019 (https://arxiv.org/pdf/1806.01156.pdf).
- **Use only if** its license is resolved and benign *domains* (not URLs) suit
  the experimental design.

### Not a fit (listed for completeness)

**Vrbančič Phishing Websites Dataset** — Mendeley `72ptz43s9v`
(https://data.mendeley.com/datasets/72ptz43s9v/1).
- **License:** CC BY 4.0 — verified on the page.
- **Why not a fit:** ships **111 engineered features, not raw URL strings** (the
  page does not provide the URLs), so it cannot support string-level analysis.

### Optional phishing feeds (gated / terms unresolved)

- **OpenPhish academic feed** — https://openphish.com/academic_use.html.
  Phishing-only. Restrictive terms stated on the page: **no commercial use, no
  third-party sharing, 60-day access, academic affiliation + attribution
  required.** **License name UNRESOLVED** (separate `terms.html` not read).
  Usable only if you apply and are approved.
- **PhishTank** — https://www.phishtank.com/faq.php (Cisco Talos). Phishing-only.
  FAQ says data is free and the API is OK for commercial/non-commercial but
  **rate-limited**; the binding **Terms of Use is a Cisco EULA — UNRESOLVED**
  (not read). Community-submitted and multi-verified.

## Expected format (Stage 1 loader)

A single local file of pre-collected, labeled URL **strings**. The loader will
expect at minimum:

| column | type   | description                         |
|--------|--------|-------------------------------------|
| `url`  | string | the URL as text (never fetched)     |
| `label`| int    | `1` = phishing, `0` = benign        |

Place the file here (e.g. `data/urls.csv`) and point `configs/stage1.yaml` at it.

## Integrity

Record a checksum so runs are reproducible and the exact input is auditable:

```bash
shasum -a 256 data/urls.csv
```

Store the resulting hash alongside the authorization notes above. The run log in
[`../results/README.md`](../results/README.md) also records the dataset checksum
for every run.
