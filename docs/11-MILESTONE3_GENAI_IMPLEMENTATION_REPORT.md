# Milestone 3 — Phase 5 GenAI implementation report

Verdict: **CONDITIONALLY PASSED**.

The Phase 5 architecture and offline behavior are implemented and tested. Gemini live
generation remains unverified because no authorized API request/key was used. All work
preserves the organizer files and existing API/database boundaries.

## Baseline and environment

The existing regression suite passed with 9 tests before changes. `py -0p` exposes only
Python 3.14.7; the project `.venv` still points to a missing Python 3.11.9 executable.
The isolated `.venv-check` environment is Python 3.14.7 and was used for verification.
`google-genai==1.75.0` was installed there and imports successfully. No credentials were
printed or changed. Mock mode remains the configured default.

Organizer hashes were captured before and after implementation; the 16-file manifests
under `docs/organizer-hashes-before.json`, `docs/organizer-hashes-after.json` and
`docs/organizer-hashes-final.json` remain unchanged. No organizer file was modified.

## Implemented architecture

- `app/llm/base.py` defines provider responses and bounded configuration/error types.
- `app/llm/gemini_provider.py` lazily constructs the official Google GenAI client,
  applies configured model/temperature/timeout, limits attempts to two, and maps empty,
  timeout and SDK failures to safe provider errors.
- `app/llm/mock_provider.py` and `app/llm/fallback.py` are deterministic and never
  masquerade as live Gemini execution. `factory.py` centralizes selection.
- `app/llm/response_parser.py` accepts plain or fenced JSON, validates the Pydantic
  composition schema, ignores non-contract extras, and rejects malformed/empty output.
- `app/knowledge/context_builder.py` validates category, merchant, trigger and customer
  relationships. `structured_retriever.py` resolves explicit digest IDs, active merchant
  offers, category templates, performance, benchmarks, trends, seasonal data, consent,
  preferences and conversation history. Missing referenced research returns no item;
  it never substitutes unrelated evidence.
- `app/validators/grounding.py` checks sender attribution, suppression keys, CTA values,
  prohibited vocabulary, currency claims and percentage evidence. It is a practical
  filter, not a guarantee of factual correctness.
- `app/llm/prompt_builder.py` and the versioned prompt files separate evidence from
  instructions, support all five categories and recipient modes, and prohibit invented
  facts, offers, citations, availability and external action claims.
- `bot.compose()` returns exactly the required five fields. The deterministic composer is
  used for mock/offline mode and as the fallback for provider, parse or grounding errors.
- `/v1/tick` uses the configured provider seam, composes from current repository context,
  derives sender/suppression fields in application code, and retains atomic deduplication.

## Canonical submission

`scripts/generate_submission.py` creates `results/mock_submission.jsonl` from the actual
30 organizer `test_pairs.json` records. `scripts/validate_submission.py` confirms exactly
30 unique IDs, required fields, valid CTA/sender attribution, non-empty content, valid
customer ownership and suppression keys. The generated artifact is explicitly mock-mode
and is not represented as a live-provider submission.

## Verification evidence

- Baseline regression: 9 passed.
- Phase 5 suite: **18 passed**, with upstream Starlette/HTTPX and SDK deprecation warnings.
- Ruff: passed.
- Syntax compilation: passed.
- `pip check`: passed.
- Google GenAI SDK import: passed.
- Canonical submission: 30 records generated and validated.
- Secret scan: no configured credential patterns found; secrets were not displayed.
- Mock composer latency: 100 runs, mean 0.003 ms, maximum 0.017 ms in the isolated
  Python 3.14.7 environment. This is not a live Gemini latency measurement.
- Live Gemini smoke: skipped; no authorized live call was configured.

## Limitations and next milestone

The Gemini adapter has not been exercised against a real model, so model availability,
account quotas, network latency and provider-specific safety responses remain unknown.
The deterministic composer covers the supplied context evidence but does not yet provide
the richer trigger ranking, conversation state machine, multi-turn cadence, suppression
policy matrix or evaluation optimization planned for Milestone 4. Python 3.11.9 remains
an environment blocker. The repository is ready for Milestone 4 advanced trigger and
intelligent conversation work; that milestone was not started here.
