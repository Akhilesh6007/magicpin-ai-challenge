"""Small SQLite connection manager used by the Phase 2–4 repositories."""
from __future__ import annotations

import sqlite3
from pathlib import Path
from threading import Lock


class Database:
    """Own schema initialization and short-lived transactions.

    Connections are opened per operation, so no connection is held across provider
    calls. The lock protects schema initialization and keeps SQLite writes predictable
    in the single-process deployment used by the challenge.
    """

    def __init__(self, path: str, schema_path: str | None = None) -> None:
        self.path = Path(path)
        self.schema_path = Path(schema_path) if schema_path else Path(__file__).with_name("schema.sql")
        self._initialized = False
        self._lock = Lock()

    def connect(self) -> sqlite3.Connection:
        if self.path != Path(":memory:"):
            self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.path.as_posix(), timeout=5, check_same_thread=False)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 5000")
        self.initialize(connection)
        return connection

    def initialize(self, connection: sqlite3.Connection) -> None:
        if self._initialized:
            return
        with self._lock:
            if not self._initialized:
                connection.executescript(self.schema_path.read_text(encoding="utf-8"))
                existing = {row[1] for row in connection.execute("PRAGMA table_info(conversations)")}
                migrations = {
                    "originating_trigger_id": "TEXT",
                    "detected_intent": "TEXT",
                    "pending_action": "TEXT",
                    "deferred_until": "TEXT",
                    "last_inbound_at": "TEXT",
                    "last_outbound_at": "TEXT",
                    "turn_number": "INTEGER NOT NULL DEFAULT 0",
                    "auto_reply_evidence": "TEXT",
                    "ended_at": "TEXT",
                }
                for column, definition in migrations.items():
                    if column not in existing:
                        connection.execute(f"ALTER TABLE conversations ADD COLUMN {column} {definition}")
                connection.commit()
                self._initialized = True

    def close(self, connection: sqlite3.Connection) -> None:
        connection.close()
