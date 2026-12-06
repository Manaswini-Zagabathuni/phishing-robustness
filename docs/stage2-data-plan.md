# Stage 2 — Data Preparation Plan (design only)

**Status: planning milestone. This document is a design, not an implementation.**
No datasets are downloaded, no URLs are accessed or resolved, and no code
implements any of this yet. The recommended dataset (PhiUSIIL) is a *candidate
pending confirmation that it is appropriate for the course* — see
[`../data/README.md`](../data/README.md), where all unresolved license,
coverage, and authorization questions are recorded and must not be treated as
settled.

## Milestone vs. roadmap stages

"Stage 2" is the project's **planning milestone** (dataset research +
experimental design). It is distinct from the numbered research/implementation
stages in the root [`../README.md`](../README.md) roadmap, which are **unchanged
and not renumbered**. This milestone produces documentation only; the
implementation milestones (loading, training, perturbation, reporting) come
later and are out of scope here.

## Offline guarantees (restated)

Every step below operates on local files and treats URLs as inert strings. No
step performs DNS, WHOIS, HTTP, or any other network contact. Registered-domain
extraction uses a **static, locally vendored Public Suffix List (PSL) snapshot**,
never a live lookup. See [`ethics-and-scope.md`](ethics-and-scope.md).

## Reproducibility contract

A preparation run is reproducible if, given the same inputs, it produces the same
outputs. To that end a run would record:

- the input dataset's **SHA-256**;
- the **resolved config SHA-256**;
- the **PSL snapshot identifier/date**;
- the **random seed**;
- library versions.

These are written to the results log (see [`../results/README.md`](../results/README.md)).
Inputs are sorted into a canonical order before any seeded operation so results
do not depend on input row order.

## Preparation steps

1. **Ingest & provenance.** Load the local CSV; compute and record its SHA-256;
   fill the provenance block in [`../data/README.md`](../data/README.md)
   (source, license, authorization basis, date).
2. **URL-string validation.** Parse each string with the standard library
   (`urllib.parse`); require a scheme and a host; apply conservative
   normalization (lowercase the scheme and host; leave the path untouched); flag
   or drop malformed rows and **record how many were dropped and why**. No
   fetching.
3. **Label checks.** An **explicit, non-empty label mapping is required** (no
   default is assumed for any dataset): the config maps each raw label value to
   the canonical convention `1 = phishing, 0 = benign`. **Unmapped label values
   are an error by default** (configurable to drop+count). Report the resulting
   class balance.
4. **Deduplication.** Remove exact duplicates on the normalized URL. **HTTP and
   HTTPS are kept distinct** — the scheme is part of the dedup key, so
   `http://x` and `https://x` are never merged — and the raw string is left
   unchanged. Only the trivial trailing-slash and leading-`www.` collapses are
   applied; **near-duplicate detection is not implemented**. Dedupe **before**
   splitting so one URL cannot appear in two splits. Record counts removed.
5. **Registered-domain extraction.** For grouping only, normalize each host to
   lowercase **IDNA-ASCII** (punycode); the original URL string is never
   changed. Compute the registered domain (eTLD+1) from the vendored PSL
   snapshot. **IP-literal hosts are grouped by their canonical IP.** Rows with
   **no registered domain** or an **invalid IDN** are not given a false
   disjointness guarantee: they are **quarantined** (excluded from all splits)
   and counted, or the run fails, per config. All of this is string processing
   against local files — no DNS/WHOIS.
6. **Domain-disjoint, balance-aware split** — see the next section.
7. **Leakage & integrity checks** — see the section after that.

## Domain-disjoint splitting method

**Goal.** Partition rows into train / validation / test so that:
(a) **no registered domain appears in more than one split** (hard requirement),
while (b) **approaching** target split sizes (e.g. 70 / 15 / 15) and (c)
**approaching** the overall class balance within each split.

Because a whole domain (all its URLs) is assigned atomically, (b) and (c) are
**targets that are approached, not guarantees**: domains vary in size and class
composition, so exact proportions and exact class balance are generally
impossible. A plain hash-of-domain split satisfies (a) and is deterministic, but
**does not aim for, and must not be claimed to produce, balanced classes or exact
proportions.** The method below instead optimizes toward (b) and (c) and then
**reports the achieved deviations**.

**Deterministic group-based assignment (proposed).**

1. Build one **group per registered domain**, recording its row count and its
   per-class counts.
2. Order the groups **deterministically**: sort by a key derived from
   `HMAC(seed, domain)` (seeded, so the order is fixed and reproducible but not
   correlated with domain text). Optionally process larger groups first to
   reduce end-of-pass imbalance — whichever ordering is chosen is fixed and
   recorded.
3. Compute each split's **targets**: target total size and target per-class
   counts from the configured ratios and the global class balance.
4. **Greedily assign** each group, in the fixed order, to the split with the
   largest **normalized** remaining deficit, so the size deficit (as a fraction
   of the split's size target) and the class-balance deficit (mean over classes,
   each as a fraction of the split's class target) are directly comparable and
   weighted equally. A soft, normalized penalty discourages — but never forbids
   — exceeding a split's size target past the configured tolerance. Ties are
   broken by split order, so assignment stays deterministic. This is a
   **heuristic**, not an optimizer.
5. After assignment, **compute and record deviations**: achieved vs. target
   split sizes and achieved vs. target per-class proportions, per split.

This is deterministic given the seed, the sorted input, and the config. It
*aims* for size and class targets; it does not promise to hit them. The recorded
deviations make any shortfall explicit rather than hidden.

## Leakage & integrity checks (must pass)

A preparation run **fails loudly** (writes no split output) if any hard check
trips. Hard checks apply to **assigned rows only** — quarantined rows are not in
any split and are reported separately:

- **Group disjointness (hard):** the grouping-key sets (registered domain, or
  canonical IP) of train, validation, and test are pairwise disjoint — **assert
  the intersections are empty**.
- **No exact-URL overlap (hard):** no normalized URL appears in more than one
  split.
- **Reported diagnostics:** host-level overlap counts across splits; achieved
  split sizes and per-class **counts** with their deviations from target; and
  the **quarantine counts** (invalid IDN, no registered domain, excluded IP).
  (Near-duplicate overlap reporting is not implemented.)

## Limitations in identifying registered domains

- Correct eTLD+1 requires the **Public Suffix List**; a naive "last two labels"
  rule mislabels multi-part suffixes (`.co.uk`, `.com.au`, `.gov.uk`).
- The **PSL changes over time**, so a dated snapshot must be pinned and recorded
  (`psl_snapshot_id`); **processing fails until it is pinned**. Results can shift
  if the snapshot changes.
- The PSL snapshot is expected in its **ASCII/punycode** form; hosts are
  normalized to IDNA-ASCII for lookup. Matching of **unicode (IDN) TLD entries**
  may be imperfect if the snapshot stores them in unicode rather than punycode.
- **Private suffixes** (e.g. `*.github.io`, `*.blogspot.com`) blur "same
  registered domain": distinct tenants share one registrable domain, so
  group-disjoint splitting may over- or under-group them.
- **IP-literal hosts** have no registered domain; they are grouped by their
  **canonical IP** (so the group is still disjoint across splits).
- **IDN / punycode:** hosts are normalized to lowercase IDNA-ASCII **for
  grouping only**; the original URL string is preserved. **Invalid IDNs are
  reported** and quarantined (or fail the run), never silently grouped.
- **Hosts with no registered domain** (single-label hosts, or a host that is
  itself a public suffix) get **no disjointness guarantee**: they are
  quarantined and counted, or the run fails — they are not forced into a split.
- **Malformed or ambiguous URLs** may not yield a host at all; these are counted
  and handled by the validation step, not guessed.

All of the above are resolved as **string/data-file operations** — never by
contacting a domain or a DNS/WHOIS service.

## Configuration

A proposed configuration for these steps is sketched in
[`../configs/data_prep.yaml`](../configs/data_prep.yaml). **No code reads that
file yet**; it records the intended parameters for review.

## Open decisions (not settled here)

- Confirmation that a **candidate dataset is appropriate for the course**
  (authorization), and the **explicit label mapping** for it (required; no
  default assumed).
- Whether to include a **benign-domain reference** (e.g. Tranco) and resolution
  of its license.
- Final **split ratios** and **size-deviation tolerance**.
- Whether ungroupable rows should **quarantine** (default) or **fail** the run
  (`on_ungroupable`), and likewise `ip_literal_policy`.
- The **PSL snapshot** to vendor and its pinned `psl_snapshot_id` (processing
  fails until pinned).

Resolved in the current implementation: unmapped labels error by default;
HTTP/HTTPS kept distinct in dedup; near-duplicate detection intentionally not
implemented; IP-literals grouped by canonical IP; IDNA-ASCII used for grouping
only with invalid IDNs reported; split objective normalized across size and
class-balance deficits (a heuristic).
