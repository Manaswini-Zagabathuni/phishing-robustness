# Local Demo API

A minimal, **local-only** HTTP interface that returns a locally-trained model's
prediction and phishing-class score for a submitted URL **string**.

**Status: implemented.** Trained model artifacts now exist under the git-ignored
results/ tree, but none is bundled in Git or the image, so you supply a local
artifact path at run time. The server **fails clearly** at startup if the
artifact path is missing rather than returning placeholder predictions.

## Contract

- The URL is an **inert string**: never resolved, fetched, visited, or executed.
  The server makes **no outbound network request**.
- Submitted URL strings are **never logged or persisted**, request logging
  records only method and path (POST bodies are excluded), and nothing is
  written to disk.
- The standalone process **always binds 127.0.0.1** (loopback). There is **no
  host override**, it cannot be made to listen on a non-loopback interface.
- Serves **exactly one** model artifact per process (no multi-model routing).
- The model artifact is loaded from a **user-supplied local path**, read-only.
- No dataset or model artifact is bundled in Git or the Docker image.

## Run locally (no Docker)

```bash
pip install -r requirements.txt
python -m src.serve --model /abs/path/to/model.joblib --config configs/baseline.yaml
# always serves on http://127.0.0.1:8000 (loopback only; no --host option)
```

Options are `--model`, `--config`, and `--port` only, there is intentionally no
`--host`/`HOST`, so the standalone server cannot bind a non-loopback address.

Query it (the example host is the non-routable `example.invalid`):

```bash
curl -s http://127.0.0.1:8000/predict \
  -H 'Content-Type: application/json' \
  -d '{"url": "http://example.invalid/login"}'
```

Example response:

```json
{
  "model": "random_forest",
  "prediction": 0,
  "phishing_score": 0.12,
  "threshold": 0.5,
  "label_meaning": {"1": "phishing", "0": "benign"},
  "normalization_applied": false
}
```

`GET /health` returns `{"status": "ok", ...}`. Pass the **same config the model
was trained with** (`baseline.yaml` for the raw model, `defense.yaml` for the
normalized one) so the serving pipeline matches training.

## Run with Docker

The image contains only code + configs, never data or artifacts. The model is
**mounted read-only and stays outside the image**, and the port is published to
the host **loopback only**. Exact commands:

```bash
docker build -t phishing-robustness-demo .

docker run --rm \
  -p 127.0.0.1:8000:8000 \
  -v /abs/path/to/model.joblib:/model/model.joblib:ro \
  -e MODEL_PATH=/model/model.joblib \
  phishing-robustness-demo
```

Then, from the host:

```bash
curl -s http://127.0.0.1:8000/predict \
  -H 'Content-Type: application/json' \
  -d '{"url": "http://example.invalid/verify"}'
```

The published mapping **`-p 127.0.0.1:8000:8000`** is required: it binds the
host side to `127.0.0.1` so the service is reachable only from the local
machine. Inside the isolated container the server binds `0.0.0.0` solely because
the image sets `PHISHING_ROBUSTNESS_IN_CONTAINER=1`; that bind is not exposed to
the network except through the loopback-only publish above. Do **not** publish
with a bare `-p 8000:8000` (that would bind all host interfaces).

## Settled

- **One** model artifact per process (`--model <file>`); no multi-model routing.
- Request **size** is capped at 64 KiB; **no rate limiting** is added.
- The standalone server is **loopback-only** with no host override.

## Notes

- Upstream inputs (dataset authorization, label mapping, pinned PSL snapshot) are
  settled, and trained artifacts exist under the git-ignored results/ tree. To
  serve, supply a local artifact path; none is bundled in Git or the image.

> URLs in this document use `example.invalid`, a reserved non-routable name, to
> avoid implying any real site.
