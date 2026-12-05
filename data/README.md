# Data

Raw datasets live in this folder but are **not committed** (see
[`../.gitignore`](../.gitignore)). Only this documentation is tracked.

## Authorization

Record, for each dataset used, that you are authorized to use it:

- **Name / version:**
- **Source (citation or URL of the dataset page, not of the samples):**
- **License / terms:**
- **Authorization basis (course permission, public research dataset, etc.):**
- **Date obtained:**

> URLs inside a dataset are inert strings. Do not visit, resolve, or execute any
> of them (see [`../docs/ethics-and-scope.md`](../docs/ethics-and-scope.md)).

## Expected format (Stage 1)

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
