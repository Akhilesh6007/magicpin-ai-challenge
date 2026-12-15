# Vera Merchant AI Assistant

Vera is a context-grounded FastAPI assistant for the Magicpin merchant challenge. It
accepts versioned category, merchant, customer and trigger contexts, ranks eligible
outreach, composes a grounded action, and persists the resulting conversation for
adaptive replies.

## Architecture

- FastAPI exposes `/v1/healthz`, `/v1/metadata`, `/v1/context`, `/v1/tick`, and
  `/v1/reply`.
- SQLite stores contexts, conversation turns, actions and recipient-scoped suppressions.
- Retrieval and grounding validate relationships, consent, expiry, attribution, CTA and
  supplied evidence before a message is returned.
- Mock mode is deterministic. Gemini is an optional provider through `google-genai`;
  provider failures fall back safely. No live provider call is required for local tests.
- Trigger ranking, multilingual intent classification, auto-reply backoff and
  allowlisted internal drafting tools are implemented without external side effects.

## Local setup

Use Python 3.11+ (the challenge target is Python 3.11.9):

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m ruff check .
.venv\Scripts\python.exe -m uvicorn bot:app --host 127.0.0.1 --port 8080 --no-access-log
```

For production/container startup, use:

```text
uvicorn bot:app --host 0.0.0.0 --port $PORT
```

Copy `.env.example` to `.env` only when needed. Keep `LLM_PROVIDER=mock` unless an
authorized Gemini key and model have been configured. Never commit `.env`, credentials,
runtime databases or evaluation logs.

## Submission

The canonical offline artifact is `submission.jsonl`; it contains exactly one record for
each of the 30 official expanded test pairs and is validated with:

```powershell
.venv\Scripts\python.exe scripts\validate_submission.py submission.jsonl
```

Known limitations: this workspace currently lacks Python 3.11.9, an authorized Gemini
key, and a connected GitHub repository, so live-provider, public-deployment and hosted
latency gates must be completed manually when those credentials are available.
