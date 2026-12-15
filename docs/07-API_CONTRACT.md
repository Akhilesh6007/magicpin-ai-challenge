# API contract verification baseline

The restored `challenge-testing-brief.md` is the source of truth. The official judge
surface contains five endpoints: `GET /v1/healthz`, `GET /v1/metadata`, `POST
/v1/context`, `POST /v1/tick`, and `POST /v1/reply`. The project keeps an optional local
`POST /v1/teardown` route for future cleanup; it is not part of the judge surface.

## Official request and response shapes

`POST /v1/context` accepts `{scope, context_id, version, payload, delivered_at}`.
`scope` is one of `category`, `merchant`, `customer`, or `trigger`; payload is the full
context object. The request is idempotent by `(scope, context_id, version)`. A higher
version atomically replaces the previous version. Success is HTTP 200 with
`{accepted: true, ack_id, stored_at}`; a stale version returns HTTP 409 with
`{accepted: false, reason: "stale_version", current_version}`; malformed input returns
HTTP 400 with `{accepted: false, reason, details}`. The payload cap is 500 KB.

`POST /v1/tick` accepts `{now, available_triggers}` and returns HTTP 200 with
`{actions: [...]}`. Each action includes `conversation_id`, `merchant_id`, optional
`customer_id`, `send_as`, `trigger_id`, `template_name`, `template_params`, `body`,
`cta`, `suppression_key`, and `rationale`. At most 20 actions may be returned per tick;
an empty list is valid.

`POST /v1/reply` accepts `{conversation_id, merchant_id, customer_id, from_role,
message, received_at, turn_number}`. Its HTTP 200 response is one of `action: send`
with `body`, `cta`, `rationale`; `action: wait` with `wait_seconds`, `rationale`; or
`action: end` with `rationale`. The judge timeout is 30 seconds.

`GET /v1/healthz` returns HTTP 200 with `{status: "ok", uptime_seconds,
contexts_loaded: {category, merchant, customer, trigger}}`. `GET /v1/metadata` returns
HTTP 200 with `team_name`, `team_members`, `model`, `approach`, `contact_email`,
`version`, and `submitted_at`.

## Current Phase 2–4 behavior

Health is implemented with the official fields and persisted context counts, plus
explicit `ready: false` and `phase: 4` markers. Context is validated and stored in
SQLite with idempotent version replacement and stale-version conflicts. Tick validates
its request, composes grounded deterministic actions from stored contexts, and deduplicates
suppression keys. Reply validates and persists conversation turns, detects repeated
auto-replies and opt-outs, and advances explicit intent without another qualification
loop. Metadata returns the official identity fields. Root `bot.compose` uses the same
deterministic mock composer and only quotes supplied context; live provider-backed
composition remains deferred.
The optional teardown route remains 501.

The complete field examples and the four payload schemas remain in the organizer brief;
this document records the verified contract without duplicating all source examples.
