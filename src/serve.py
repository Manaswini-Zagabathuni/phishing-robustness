"""Minimal LOCAL-ONLY prediction API for a locally-trained model.

    python -m src.serve --model /abs/path/to/model.joblib --config configs/baseline.yaml

Accepts a URL *string* and returns the loaded model's class prediction and
phishing-class score. Standard-library HTTP server only (no web framework).

Strict contract:
  * The URL is an INERT STRING. It is never resolved, fetched, visited, or
    executed, and the server makes no outbound network request of any kind.
  * Submitted URL strings are NEVER logged or persisted — request logging omits
    the body, and nothing is written to disk.
  * The standalone process ALWAYS binds 127.0.0.1 (loopback). There is no host
    override — it cannot be made to listen on a non-loopback interface. A single
    explicit env var (PHISHING_ROBUSTNESS_IN_CONTAINER=1), set ONLY by the
    Docker image, binds 0.0.0.0 inside the isolated container, which the host
    must publish to 127.0.0.1 only (see docs/demo-api.md).
  * Serves exactly ONE model artifact per process (no multi-model routing).
  * The model artifact is loaded from a USER-SUPPLIED local path (treated as
    read-only; the server only reads it). If no artifact exists, the server
    FAILS CLEARLY at startup rather than serving placeholder predictions.

No dataset or model artifact is bundled in Git or the Docker image; the path is
provided at run time.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import baseline
from . import config as _config
from . import features
from . import normalize as _normalize

MAX_BODY_BYTES = 64 * 1024  # cap request body size

# Populated at startup by main(); the handler reads these.
_STATE = {
    "model": None,
    "model_name": None,
    "threshold": 0.5,
    "apply_norm": False,
    "policy": {},
}


def _predict_url(url: str) -> dict:
    """Pure function: inert string -> prediction. No I/O, no network."""
    if _STATE["apply_norm"]:
        url = _normalize.normalize_url(url, _STATE["policy"]).normalized
    x = features.vectorize(url)
    score = float(baseline.predict_scores(_STATE["model"], [x])[0])
    pred = 1 if score >= _STATE["threshold"] else 0
    return {
        "model": _STATE["model_name"],
        "prediction": pred,
        "phishing_score": score,
        "threshold": _STATE["threshold"],
        "label_meaning": {"1": "phishing", "0": "benign"},
        "normalization_applied": _STATE["apply_norm"],
    }


class Handler(BaseHTTPRequestHandler):
    server_version = "phishing-robustness-local/1"

    def log_message(self, fmt, *args):
        # Log method/path/status only — NEVER the request body (which holds the
        # URL). POST paths carry no URL, so this leaks nothing submitted.
        sys.stderr.write("%s - %s\n" % (self.command, self.path))

    def _send(self, code, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/health", "/healthz"):
            self._send(200, {"status": "ok", "model": _STATE["model_name"]})
        elif self.path == "/":
            self._send(200, {
                "usage": "POST /predict with JSON {\"url\": \"<string>\"}",
                "model": _STATE["model_name"],
                "note": "URLs are treated as inert strings and are not logged.",
            })
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/predict":
            self._send(404, {"error": "not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
        except ValueError:
            self._send(400, {"error": "invalid Content-Length"})
            return
        if length <= 0 or length > MAX_BODY_BYTES:
            self._send(400, {"error": "missing or oversized body"})
            return
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw.decode("utf-8"))
            url = data["url"]
            if not isinstance(url, str):
                raise ValueError
        except (ValueError, KeyError, UnicodeDecodeError):
            # Do not echo the body/URL back in the error.
            self._send(400, {"error": "expected JSON object with string field 'url'"})
            return
        try:
            self._send(200, _predict_url(url))
        finally:
            del url  # do not retain the submitted string


def load_model_or_exit(model_path: str):
    if not model_path or not os.path.isfile(model_path):
        print(f"ERROR: model artifact not found at {model_path!r}. Train one with "
              f"`python -m src.train ...` and point --model at the .joblib file. "
              f"The server never produces placeholder predictions.", file=sys.stderr)
        raise SystemExit(2)
    try:
        import joblib
        return joblib.load(model_path)
    except Exception as exc:  # noqa: BLE001 - surface any load failure clearly
        print(f"ERROR: failed to load model artifact {model_path!r}: {exc}",
              file=sys.stderr)
        raise SystemExit(2)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m src.serve",
        description="Local-only prediction API for a locally-trained model.",
    )
    parser.add_argument("--model", default=os.environ.get("MODEL_PATH"),
                        help="path to a trained .joblib artifact (read-only)")
    parser.add_argument("--config", default=os.environ.get("CONFIG_PATH", "configs/baseline.yaml"),
                        help="config the model was trained with (normalization/threshold)")
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8000")))
    args = parser.parse_args(argv)

    # Loopback-only by design: there is NO host override. The only way to bind a
    # non-loopback address is container mode (explicit env set solely by the
    # Docker image); that bind is reachable only inside the isolated container
    # and must be published to 127.0.0.1 on the host.
    in_container = os.environ.get("PHISHING_ROBUSTNESS_IN_CONTAINER") == "1"
    bind_host = "0.0.0.0" if in_container else "127.0.0.1"

    model = load_model_or_exit(args.model)
    cfg = _config.load_config(args.config) if os.path.isfile(args.config) else {}
    norm_cfg = cfg.get("normalization", {}) or {}
    policy = dict(_normalize.DEFAULT_POLICY)
    policy.update(norm_cfg.get("policy", {}) or {})

    _STATE.update({
        "model": model,
        "model_name": os.path.splitext(os.path.basename(args.model))[0],
        "threshold": cfg.get("threshold", 0.5),
        "apply_norm": norm_cfg.get("enabled", False),
        "policy": policy,
    })

    httpd = ThreadingHTTPServer((bind_host, args.port), Handler)
    where = (f"0.0.0.0:{args.port} INSIDE CONTAINER — publish to 127.0.0.1 only"
             if in_container else f"http://127.0.0.1:{args.port}")
    print(f"Serving on {where}  (model={_STATE['model_name']}, "
          f"normalization={_STATE['apply_norm']}). URLs are inert and not logged.",
          file=sys.stderr)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
