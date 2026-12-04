# Voice Agent Auditor

Audits transcripts of automated loan-collection calls for policy violations.
Yubi Engineering Campus Challenge, Problem 4: AI Voice Agent Safety & Invariant Verification.

## Run (one command)

    make run

Without `make` (for example on Windows):

    docker build -t yubi-auditor .
    docker run --rm yubi-auditor

This audits 2,000 synthetic calls and stores the violations in SQLite inside the container.

| Task | Command |
|---|---|
| Tests | `make test` |
| Dashboard on http://localhost:8501 | `make dashboard` |
| Regenerate pinned requirements | `make lock` |

Without `make`:

    docker build --target test -t yubi-auditor-test .
    docker run --rm yubi-auditor-test
    docker build --target ui -t yubi-auditor-ui .
    docker run --rm -p 127.0.0.1:8501:8501 yubi-auditor-ui

## Execution flow

    calls (JSONL) -> validation -> hard rules + text classifier -> results (JSONL)
                  -> SQLite -> dashboard / API -> human confirms or rejects

| Check | Method |
|---|---|
| Calling hours (08:00-19:00 IST), identity before amount, wrong amount, opt-out | Deterministic rules |
| Threat, abuse, false promise | Character n-grams + logistic regression |
| Uncertain text cases | Review queue; optional local LLM note |

Thresholds are in `config/policies.yaml`.

## Local development (Python 3.12, uv)

Set `PYTHONPATH=src` (PowerShell: `$env:PYTHONPATH="src"`), then:

    uv sync --group ui
    uv run pytest -q
    uv run python -m auditor.pipeline data/sample_calls.jsonl
    uv run python -m auditor.storage out/results.jsonl
    uv run uvicorn auditor.api:app            # API docs at /docs
    uv run python -m auditor.classifier.evaluate
    uv run python benchmarks/benchmark.py --count 100000
    uv run python benchmarks/latency.py

Optional LLM judge (needs Ollama; off by default):

    ollama pull qwen2.5:1.5b
    uv run python -m auditor.pipeline data/sample_calls.jsonl --llm

## Layout

`src/auditor/` code, `tests/` unit, invariant and adversarial tests,
`benchmarks/` timing scripts, `config/` policies, `data/` synthetic sample.

## Limits

All data is synthetic. The input is text; speech-to-text is outside this project.
The API and dashboard have no login. See SUBMISSION.md.
