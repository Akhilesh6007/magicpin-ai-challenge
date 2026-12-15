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

## Live release

The public gateway is deployed through the existing Vercel project at
`https://magicpin-ai-challenge-ak6007.vercel.app`, with Swagger UI at
`https://magicpin-ai-challenge-ak6007.vercel.app/docs`. Vercel performs external
rewrites only; the FastAPI backend and SQLite state remain on Render at
`https://magicpin-vera-ai-agy7.onrender.com`. The free Render service uses ephemeral
SQLite storage and is currently configured with `LLM_PROVIDER=mock`.
Switching to Gemini requires entering a newly rotated `LLM_API_KEY` directly in
Render; never commit or paste credentials into the repository or chat.

The responsive React/Vite dashboard lives in `frontend/` and includes Overview,
Merchants, Customers, AI Playground and Conversation Simulator views. The playground
and simulator call the real same-origin `/v1/context`, `/v1/tick` and `/v1/reply`
routes with isolated synthetic IDs; they do not generate fake responses or send real
merchant outreach.

## Submission

The canonical offline artifact is `submission.jsonl`; it contains exactly one record for
each of the 30 official expanded test pairs and is validated with:

```powershell
.venv\Scripts\python.exe scripts\validate_submission.py submission.jsonl
```

Known release gates: the local workspace uses Python 3.14.7 because Python 3.11.9 is
not installed; the public service remains in mock mode until the previously exposed
Gemini key is revoked and replaced; and the official judge simulator needs its own
LLM credential. GitHub publication and public API smoke verification are complete.
