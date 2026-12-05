# Results

Generated outputs live here but are **not committed** (see
[`../.gitignore`](../.gitignore)). Only this schema documentation is tracked.
This folder stays empty until an experiment is actually run.

## Logging rule

Results are written **by code only**, appended to a log file, and never edited by
hand. This keeps every number traceable to a specific run and input, and ensures
no result is invented.

## Run-log schema

Each run appends one or more rows (one per metric) to `results/runs.csv` with
these columns:

| column          | type   | description                                      |
|-----------------|--------|--------------------------------------------------|
| `run_id`        | string | unique id for the run (e.g. UUID or timestamp)   |
| `timestamp_utc` | string | ISO-8601 UTC time the run started                |
| `stage`         | string | pipeline stage (e.g. `stage1`)                   |
| `dataset`       | string | dataset name/version                             |
| `dataset_sha256`| string | SHA-256 of the input data file                   |
| `config_sha256` | string | SHA-256 of the resolved config                   |
| `seed`          | int    | random seed used                                 |
| `metric`        | string | metric name (e.g. `n_rows`, `accuracy`)          |
| `value`         | float  | metric value                                     |
| `notes`         | string | optional free-text context                       |

Richer per-run artifacts (e.g. full config snapshots, metric JSON) may be stored
in a per-run subfolder named by `run_id`.
