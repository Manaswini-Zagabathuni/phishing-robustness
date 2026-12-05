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

## Authorization

Record, for each dataset used, that you are authorized to use it:

- **Name / version:**
- **Source (citation or URL of the dataset page, not of the samples):**
- **License / terms:**
- **Authorization basis (course permission, public research dataset, etc.):**
- **Date obtained:**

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
