# Requirements traceability

| Requirement | Artifact | Verification | State |
|---|---|---|---|
| Source inspection and integrity | `docs/organizer-hashes-*.json` | before/after SHA-256 comparison | PASS |
| Exact endpoint contracts | `docs/07-API_CONTRACT.md` | official testing brief review | PASS, implementation pending |
| Composer signature | `bot.py`, `app/services/composer_service.py` | grounded contract test | Deterministic mock implemented |
| Provider-independent LLM interface | `app/llm/*` | mock/configuration/parser tests | PASS; Gemini network unverified |
| Four-context validation | `app/knowledge/context_builder.py` | ownership/integrity tests | PASS |
| Structured retrieval | `app/knowledge/structured_retriever.py` | explicit-ID and injection tests | PASS |
| Grounding and output validation | `app/validators/grounding.py`, `app/llm/response_parser.py` | taboo/JSON tests | PASS, residual limits documented |
| Prompt engineering | `app/prompts/*`, `app/llm/prompt_builder.py` | static review and prompt tests | PASS |
| Canonical 30-case submission | `scripts/generate_submission.py`, `scripts/validate_submission.py` | generated mock artifact | PASS |
| Five official routes | `app/api/v1` | TestClient smoke test | Foundation contracts implemented |
| Settings and provider selection | `app/config.py` | import/smoke | Implemented config only |
| Database design | `docs/06-SYSTEM_ARCHITECTURE.md` | design review | Planned |
| AI workflow and policies | `docs/04-BUSINESS_RULES.md` | official brief review | Planned |
| Dataset counts and relationships | `scripts/validate_dataset.py` | generated-data validation | PASS |
| Environment and dependencies | `requirements*.txt`, report | pip check and audit | PASS on Python 3.14.7 |
| Secret protection | `.gitignore`, verification results | pattern scan and config review | PASS, limited scan |
| Deployment preparation | `Dockerfile`, `render.yaml` | static inspection | Not deployed |
| Phase boundaries | route tests and status | explicit 501/exception behavior | PASS |
| Trigger expiry, consent and ranking | `app/policies/*`, `app/engines/trigger_ranker.py`, `app/engines/decision_engine.py` | Milestone 4 unit tests and tick replay | PASS |
| Recipient suppression and atomic action/conversation | `app/repositories/suppression_repository.py`, `app/repositories/action_repository.py` | duplicate tick/opt-out persistence checks | PASS |
| Persistent conversation state and intent handoff | `app/repositories/conversation_repository.py`, `app/engines/*`, `app/api/v1/reply.py` | 25-test suite and replay routing | PASS |
| Allowlisted internal tools | `app/tools/registry.py` | registry allowlist test | PASS |
