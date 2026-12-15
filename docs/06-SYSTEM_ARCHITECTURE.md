# System architecture and database baseline
```mermaid
flowchart LR
 A[Request] --> B[Schema validation] --> C[Context retrieval]
 C --> D[Rules and classification] --> E[Knowledge retrieval]
 E --> F[Prompt construction] --> G[Provider interface]
 G --> H[Parse and validate grounding] --> I[Atomic persistence] --> J[JSON response]
```
The Phase 2–4 foundation now validates HTTP payloads, persists contexts and turns, and
reports health/metadata. Route modules will call services in later phases; services
will orchestrate policies/engines/retrievers; repositories own SQL.
Provider interface will accept bounded structured context and return parsed candidate
content; fallback must pass the same validators, never fabricate an offer.

Proposed schema (design, not executable): contexts PK(context_id, version), tenant_id,
payload_json, created_at; unique active version per context. Conversations PK(id),
tenant_id, context_id, context_version, customer_id, state, updated_at; composite FK
to contexts. Turns PK(id), conversation_id FK, sequence, role, body, created_at;
UNIQUE(conversation_id, sequence). Suppressions PK(tenant_id, customer_id, key),
expires_at; actions PK(id), tenant_id, request_id, action_key, status, payload_json;
UNIQUE(tenant_id, request_id, action_key). Customer identity must be tenant scoped.
Indexes: conversations(tenant_id, customer_id, updated_at), turns(conversation_id,
sequence), suppressions(expires_at), actions(tenant_id, request_id).

Atomic context replacement: validate complete payload before BEGIN IMMEDIATE, insert
next version and switch active pointer in one transaction; reject conflicting expected
version. Retain versions referenced by conversations. Reply writes turn and state
together. Tick atomically reserves suppression and action keys with unique constraints.
Never hold transactions across provider calls; recheck version before commit. Cleanup
deletes expired unreferenced test data only, in bounded transactions. SQLite foreign
keys, busy timeout and migration versioning must be enabled when Phase 4 implements DB.

```mermaid
stateDiagram-v2
 [*] --> Idle
 Idle --> Engaged: eligible trigger
 Engaged --> AwaitingReply: validated draft
 AwaitingReply --> Engaged: user intent
 AwaitingReply --> Suppressed: opt out
 Engaged --> Handoff: supported intent
 Handoff --> Closed: recorded action
 Suppressed --> Closed
```
This state machine is provisional; auto-replies must not advance user intent.
