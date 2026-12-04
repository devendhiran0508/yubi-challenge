# Pinned: base image, and every package with its hash (exported from uv.lock).
FROM python:3.12.10-slim AS base
WORKDIR /app
ENV PYTHONPATH=/app/src PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
# Only what the audit itself needs, to keep the first build fast.
COPY requirements.txt ./
RUN pip install --require-hashes -r requirements.txt
COPY config config
COPY data data
COPY src src

# Dashboard and API.
FROM base AS ui
COPY requirements-ui.txt ./
RUN pip install --require-hashes -r requirements-ui.txt
CMD ["sh", "-c", "python -m auditor.pipeline data/sample_calls.jsonl && python -m auditor.storage out/results.jsonl && streamlit run src/auditor/dashboard.py --server.address 0.0.0.0 --server.headless true"]

FROM base AS test
COPY requirements-test.txt ./
RUN pip install --require-hashes -r requirements-test.txt
COPY pytest.ini ./
COPY tests tests
CMD ["pytest", "-q"]

# Last stage, so a plain "docker build ." produces this one.
FROM base AS app
CMD ["sh", "-c", "python -m auditor.pipeline data/sample_calls.jsonl && python -m auditor.storage out/results.jsonl"]
