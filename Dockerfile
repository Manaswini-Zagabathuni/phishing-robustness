# Local-only prediction API image.
#
# Bundles ONLY the code and configs — never datasets or model artifacts (see
# .dockerignore). The model .joblib is mounted read-only at run time, and the
# port is published to the host loopback only (see docs/demo-api.md).

FROM python:3.12-slim

# Non-root user; the image never needs to write to the model path.
RUN useradd --create-home --uid 10001 appuser
WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Code and configs only (data/, results/, artifacts excluded by .dockerignore).
COPY src/ ./src/
COPY configs/ ./configs/

USER appuser

# Container mode: this explicit flag (set ONLY here) is the sole way to bind
# 0.0.0.0, and it is reachable only inside the isolated container network. The
# host MUST publish it to 127.0.0.1 only (docker run -p 127.0.0.1:8000:8000 ...).
# The standalone process has no host override and always binds 127.0.0.1.
ENV PHISHING_ROBUSTNESS_IN_CONTAINER=1 PORT=8000 CONFIG_PATH=configs/baseline.yaml
EXPOSE 8000

# MODEL_PATH must be provided at run time (mount a read-only artifact):
#   docker run --rm -p 127.0.0.1:8000:8000 \
#     -v /abs/path/model.joblib:/model/model.joblib:ro \
#     -e MODEL_PATH=/model/model.joblib phishing-robustness-demo
ENTRYPOINT ["python", "-m", "src.serve"]
