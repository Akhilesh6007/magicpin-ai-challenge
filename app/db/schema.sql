PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS contexts (
    scope TEXT NOT NULL,
    context_id TEXT NOT NULL,
    version INTEGER NOT NULL CHECK (version >= 1),
    payload_json TEXT NOT NULL,
    delivered_at TEXT NOT NULL,
    stored_at TEXT NOT NULL,
    PRIMARY KEY (scope, context_id)
);

CREATE TABLE IF NOT EXISTS context_versions (
    scope TEXT NOT NULL,
    context_id TEXT NOT NULL,
    version INTEGER NOT NULL CHECK (version >= 1),
    payload_json TEXT NOT NULL,
    delivered_at TEXT NOT NULL,
    stored_at TEXT NOT NULL,
    PRIMARY KEY (scope, context_id, version)
);

CREATE TABLE IF NOT EXISTS conversations (
    conversation_id TEXT PRIMARY KEY,
    merchant_id TEXT,
    customer_id TEXT,
    originating_trigger_id TEXT,
    state TEXT NOT NULL DEFAULT 'active',
    detected_intent TEXT,
    pending_action TEXT,
    deferred_until TEXT,
    last_inbound_at TEXT,
    last_outbound_at TEXT,
    turn_number INTEGER NOT NULL DEFAULT 0,
    auto_reply_evidence TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    ended_at TEXT
);

CREATE TABLE IF NOT EXISTS conversation_turns (
    conversation_id TEXT NOT NULL REFERENCES conversations(conversation_id) ON DELETE CASCADE,
    turn_number INTEGER NOT NULL CHECK (turn_number >= 1),
    from_role TEXT NOT NULL,
    body TEXT NOT NULL,
    received_at TEXT NOT NULL,
    created_at TEXT NOT NULL,
    PRIMARY KEY (conversation_id, turn_number)
);

CREATE TABLE IF NOT EXISTS actions (
    action_key TEXT PRIMARY KEY,
    trigger_id TEXT NOT NULL,
    merchant_id TEXT NOT NULL,
    customer_key TEXT NOT NULL,
    suppression_key TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS suppressions (
    recipient_key TEXT NOT NULL,
    suppression_key TEXT NOT NULL,
    reason TEXT NOT NULL,
    expires_at TEXT,
    created_at TEXT NOT NULL,
    PRIMARY KEY (recipient_key, suppression_key)
);

CREATE INDEX IF NOT EXISTS idx_contexts_scope ON contexts(scope);
CREATE INDEX IF NOT EXISTS idx_turns_conversation ON conversation_turns(conversation_id, turn_number);
CREATE INDEX IF NOT EXISTS idx_actions_trigger ON actions(trigger_id);
CREATE INDEX IF NOT EXISTS idx_suppressions_expiry ON suppressions(expires_at);
