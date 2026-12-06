# Defense Stage, Defensive URL Normalization

**Status: implemented and run.** The defense variant was trained on the same
prepared splits as the baseline; its clean-data effect is near-neutral (saved
URL-free under the git-ignored results/ tree). **No robustness results are
claimed**: the robustness evaluator was not run, because no authorized benchmark
was supplied. This is a defensive canonicalizer; it does **not** implement URL
evasion/attack transformations.

## Purpose

Fold superficial, label-preserving variation in a URL **string** toward a single
canonical form before featurization, so the classifier sees fewer cosmetic
differences. The same policy is applied to train, validation, and test.

## Baseline vs. defense (comparison design)

- **Primary baseline** (`configs/baseline.yaml`): `normalization.enabled: false`,
  so it trains on **raw** URL strings.
- **Defense variant** (`configs/defense.yaml`): `normalization.enabled: true`
  with the conservative folds below. It is identical to the baseline in seed,
  threshold, models, and model params, and is run on the **same prepared
  splits**, so raw-vs-normalized results can be compared later.

**Normalization is applied only in the training pipeline.** Data preparation and
deduplication operate on the **original** URL strings and do not normalize, so
the splits are identical for both configs.

The defense is an **experimental** measure. The conservative folds are chosen to
be label-preserving, but normalization is **not a guarantee that two
pre-normalization URLs would elicit equivalent behavior from a real server**,
it only reduces superficial string variation seen by the model.

## Conservative folds enabled by `configs/defense.yaml`

`lowercase_scheme`, `lowercase_host`, `idna_ascii_host`, `strip_default_port`,
`strip_fragment`, `remove_dot_segments`, `collapse_duplicate_slashes`, and
`uppercase_percent_encoding`. Every semantics-changing fold
(`decode_unreserved_percent_encoding`, `sort_query_params`, `strip_leading_www`,
`strip_trailing_slash`) is **off**.

## Offline / defensive contract

- Pure string operations (`urllib.parse` + the PSL module's string-only
  `to_idna_ascii`). URLs are never resolved, fetched, or visited; no network.
- The original string is kept in memory **only** to compare against the
  normalized form (to count how many strings changed). **No URL, original or
  normalized, is written to any report or summary.** Reports carry counts only.
- `src/normalize.py` never mutates its input and is deterministic.

## Policy (`configs/baseline.yaml` → `normalization.policy`)

Identity-preserving folds (default **on**):

| option | what it changes |
|---|---|
| `lowercase_scheme` | `HTTP` → `http` |
| `lowercase_host` | `Example.COM` → `example.com` |
| `idna_ascii_host` | IDN/homograph host → punycode (`münchen` → `xn--mnchen-3ya`) |
| `strip_default_port` | drop `:80` (http) / `:443` (https) |
| `strip_fragment` | drop `#…` (fragments are not sent to servers) |
| `remove_dot_segments` | RFC 3986 `/a/./b/../c` → `/a/c` |
| `collapse_duplicate_slashes` | `//a///b` → `/a/b` (path only) |
| `uppercase_percent_encoding` | `%2f` → `%2F` (hex-digit case only) |

Opt-in folds that **may change how a server interprets the URL** (default
**off**):

| option | caveat |
|---|---|
| `decode_unreserved_percent_encoding` | `%41`→`A` only for RFC 3986 unreserved chars; still a semantic change for some servers |
| `sort_query_params` | reorders `a=1&b=2`; order is significant to some APIs |
| `strip_leading_www` | changes the host identity (`www.x` vs `x`) |
| `strip_trailing_slash` | `/path/` vs `/path` can differ server-side |

## Reported (URL-free)

The metrics summary records the effective policy and, per split, the row count,
how many strings **changed** under normalization, and how many hosts were
**invalid IDNs** (left unchanged, flagged), counts only, never URLs.

## Limitations

- Normalization reduces superficial variance; it is **not** a robustness
  guarantee and, on its own, proves nothing about robustness.
- `idna_ascii_host` expects the PSL/host handling caveats from
  [`stage2-data-plan.md`](stage2-data-plan.md); invalid IDNs are flagged, not
  normalized.
- Percent-decoding and query sorting can alter server-side meaning, which is why
  they are off by default.
- It is applied equally to all inputs, so it cannot distinguish benign cosmetic
  variation from deliberately crafted inputs, evaluating that is a later,
  separate stage and is out of scope here.

## Settled

- **Opt-in semantics-changing folds stay off** (in both configs).
- Primary baseline uses **raw** strings; the **defense variant** enables the
  conservative folds independently, for later comparison on the same splits.
- Normalization runs **only in the training pipeline**; **data preparation and
  deduplication keep the original strings**.

## Upstream inputs (settled)

- Dataset (PhiUSIIL, UCI #967), authorization, label mapping, and the pinned PSL
  snapshot are all settled; see `../data/README.md` and `configs/data_prep.yaml`.
