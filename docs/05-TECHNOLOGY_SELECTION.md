# Technology selection and decisions
Python 3.11 is the target; FastAPI/Pydantic provide HTTP validation; Settings handles
environment configuration, SecretStr redacts credentials. SQLite avoids unnecessary
infrastructure. HTTPX and `google-genai` 1.75.0 support provider calls; Gemini and mock
providers share a provider-independent interface in Phase 5. Pytest/Asyncio, Ruff and
pip-audit support verification.
Docker/Render configuration is preparatory only. No frontend, vector database or
microservices are needed. Dependency ranges permit compatible security updates;
verification records actual installed versions separately.

Design deviations decided before scaffold creation: no fabricated organizer files,
no guessed request/response models, no executable SQL before identity/schema review,
no invented mock responses. Future modules contain status docstrings only. Health is
Health now reports the official liveness fields with persisted counts and a truthful
ready=false marker. Metadata, context persistence, tick validation and reply turn
recording are implemented in the Phase 2–4 foundation; AI business behavior remains
deferred to later phases.
