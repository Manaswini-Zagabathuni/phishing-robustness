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
3. **Label checks.** Assert every label is in {0, 1}; **standardize to the
   project convention `1 = phishing, 0 = benign`**, re-mapping sources that use
   the opposite polarity (e.g. PhiUSIIL) and recording the re-mapping; report the
   resulting class balance.
4. **Deduplication.** Remove exact duplicates on the normalized URL; collapse
   trivial variants (trailing slash, `http`/`https`, leading `www.`); dedupe
   **before** splitting so one URL cannot appear in two splits. Record counts
   removed.
5. **Registered-domain extraction.** Compute the registered domain (eTLD+1) for
   each URL's host using the vendored PSL snapshot. Handle, and count, the hard
   cases (see Limitations). This is purely string processing against a local
   file.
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
4. **Greedily assign** each group, in the fixed order, to the split whose
   assignment most reduces a combined deviation objective — e.g. the sum of
   remaining size deficit and remaining per-class deficits — subject to not
   overfilling a split past a configured tolerance. Ties broken by the seeded
   key, so assignment stays deterministic.
5. After assignment, **compute and record deviations**: achieved vs. target
   split sizes and achieved vs. target per-class proportions, per split.

This is deterministic given the seed, the sorted input, and the config. It
*aims* for size and class targets; it does not promise to hit them. The recorded
deviations make any shortfall explicit rather than hidden.

## Leakage & integrity checks (must pass)

A preparation run **fails loudly** (writes no split output) if any check trips:

- **Domain disjointness (hard):** the registered-domain sets of train,
  validation, and test are pairwise disjoint — **assert the intersections are
  empty**.
- **No exact-URL overlap:** no normalized URL appears in more than one split.
- **Reported (not fail-by-default) diagnostics:** host-level and near-duplicate
  overlap counts across splits; achieved split sizes and per-class proportions
  with their deviations from target; count of rows dropped in validation and of
  hosts with no resolvable registered domain.

## Limitations in identifying registered domains

- Correct eTLD+1 requires the **Public Suffix List**; a naive "last two labels"
  rule mislabels multi-part suffixes (`.co.uk`, `.com.au`, `.gov.uk`).
- The **PSL changes over time**, so a dated snapshot must be pinned and recorded;
  results can shift if the snapshot changes.
- **Private suffixes** (e.g. `*.github.io`, `*.blogspot.com`) blur "same
  registered domain": distinct tenants share one registrable domain, so
  domain-disjoint grouping may over- or under-group them.
- **IP-literal hosts** have no registered domain; they need a separate,
  documented grouping rule (e.g. group by the IP literal, or exclude).
- **IDN / punycode** and letter case require normalization before comparison.
- **Malformed or ambiguous URLs** may not yield a host at all; these are counted
  and handled by the validation step, not guessed.

All of the above are resolved as **string/data-file operations** — never by
contacting a domain or a DNS/WHOIS service.

## Configuration

A proposed configuration for these steps is sketched in
[`../configs/data_prep.yaml`](../configs/data_prep.yaml). **No code reads that
file yet**; it records the intended parameters for review.

## Open decisions (not settled here)

- Confirmation that **PhiUSIIL is appropriate for the course** (authorization).
- Whether to include a **benign-domain reference** (e.g. Tranco) and resolution
  of its license.
- Final **split ratios**, **class-balance target**, and **deviation tolerance**.
- Whether **near-duplicate collapsing** in step 4 is desired or too aggressive.
- The **PSL snapshot** to vendor and its versioning policy.
