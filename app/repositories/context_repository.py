"""Transactional context storage with idempotent version replacement."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
from typing import Any

from app.db.connection import Database


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


@dataclass(frozen=True)
class ContextWriteResult:
    accepted: bool
    stale: bool
    current_version: int | None
    stored_at: str


class ContextRepository:
    def __init__(self, database: Database) -> None:
        self.database = database

    def upsert(self, scope: str, context_id: str, version: int,
               payload: dict[str, Any], delivered_at: str) -> ContextWriteResult:
        stored_at = utc_now()
        connection = self.database.connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            current = connection.execute(
                "SELECT version, stored_at FROM contexts WHERE scope = ? AND context_id = ?",
                (scope, context_id),
            ).fetchone()
            if current and version < current["version"]:
                connection.rollback()
                return ContextWriteResult(False, True, current["version"], current["stored_at"])
            if current and version == current["version"]:
                connection.rollback()
                return ContextWriteResult(True, False, version, current["stored_at"])
            encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
            connection.execute(
                "INSERT OR IGNORE INTO context_versions "
                "(scope, context_id, version, payload_json, delivered_at, stored_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (scope, context_id, version, encoded, delivered_at, stored_at),
            )
            connection.execute(
                "INSERT INTO contexts (scope, context_id, version, payload_json, delivered_at, stored_at) "
                "VALUES (?, ?, ?, ?, ?, ?) "
                "ON CONFLICT(scope, context_id) DO UPDATE SET version=excluded.version, "
                "payload_json=excluded.payload_json, delivered_at=excluded.delivered_at, stored_at=excluded.stored_at",
                (scope, context_id, version, encoded, delivered_at, stored_at),
            )
            connection.commit()
            return ContextWriteResult(True, False, version, stored_at)
        except Exception:
            connection.rollback()
            raise
        finally:
            self.database.close(connection)

    def get(self, scope: str, context_id: str) -> dict[str, Any] | None:
        connection = self.database.connect()
        try:
            row = connection.execute(
                "SELECT version, payload_json, delivered_at, stored_at FROM contexts "
                "WHERE scope = ? AND context_id = ?", (scope, context_id)
            ).fetchone()
            if row is None:
                return None
            return {
                "version": row["version"],
                "payload": json.loads(row["payload_json"]),
                "delivered_at": row["delivered_at"],
                "stored_at": row["stored_at"],
            }
        finally:
            self.database.close(connection)

    def counts(self) -> dict[str, int]:
        connection = self.database.connect()
        try:
            counts = {"category": 0, "merchant": 0, "customer": 0, "trigger": 0}
            rows = connection.execute("SELECT scope, COUNT(*) AS count FROM contexts GROUP BY scope")
            for row in rows:
                counts[row["scope"]] = row["count"]
            return counts
        finally:
            self.database.close(connection)
