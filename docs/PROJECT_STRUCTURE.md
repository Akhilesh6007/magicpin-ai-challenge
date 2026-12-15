# Project structure

Organizer filenames are reserved, not fabricated. Dataset and examples directories are
placeholders until originals arrive. .venv is pre-existing and preserved.

| Module group | Purpose | Phase |
|---|---|---|
| app/core | constants, exceptions, enums, logging, security, deadlines | 3 |
| app/schemas | category, merchant, customer, trigger, context, message, conversation, tick, reply, health, metadata | 2 |
| app/services | context_service, composer_service, trigger_service, conversation_service, intent_service, retrieval_service, language_service, action_service, cleanup_service | 3 |
| app/engines | decision_engine, engagement_engine, trigger_ranker, auto_reply_detector, intent_classifier, conversation_state_machine, personalization_engine | 6 |
| app/llm | base, factory, gemini_provider, mock_provider, fallback, response_parser, prompt_builder | 5 |
| app/knowledge | context_builder, category_retriever, offer_retriever, research_retriever, benchmark_retriever, customer_retriever | 5 |
| app/policies | consent, suppression, trigger_expiry, session_window, outreach_frequency, sender_attribution, category_compliance | 8 |
| app/repositories | base, context_repository, conversation_repository, suppression_repository, action_repository | 4 |
| app/db | connection | 4 |
| app/tools | registry, offer_planner, campaign_drafter, performance_analyzer, onboarding_handler | 7 |
| app/validators | grounding, output, language, cta, context_integrity | 8 |
| app/utils | clock, ids, hashing, json_utils, text_utils | 3 |

app/main.py assembles FastAPI; config.py loads settings; dependencies.py constructs
settings (Phase 1). api/router.py and api/v1/* assemble provisional routes (Phase 1;
contract implementation Phase 3). bot.py exports app and the deterministic grounded
compose implementation (live provider composition Phase 5). prompts/* are placeholders.
db/schema.sql is a design pointer; db/migrations is reserved for Phase 4.
tests/conftest.py and integration/test_foundation.py cover foundation behavior;
unit/contract/evaluation/security/performance/fixtures await their respective phases.
scripts/initialize_phase1.py creates missing scaffold files only; validate_dataset.py is
implemented for Phase 1 source verification while other scripts explicitly exit
unavailable until later phases. docs/01–10 cover scope through acceptance;
docs/adr reserves architecture decisions. data/logs/results hold ignored runtime output.
requirements*.txt and pyproject.toml define dependencies/checks; Dockerfile, .dockerignore
and render.yaml prepare Phase 10 deployment. .env.example documents configuration;
.gitignore protects local artifacts. README.md is the local entry guide.
