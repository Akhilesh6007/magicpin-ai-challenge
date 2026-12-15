"""Recipient-scoped, expiry-aware suppression persistence."""
from __future__ import annotations

from datetime import datetime, timezone

from app.db.connection import Database


def _parse(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


class SuppressionRepository:
    def __init__(self, database: Database) -> None:
        self.database = database

    def is_suppressed(self, recipient_key: str, suppression_key: str, now: str | None = None) -> bool:
        connection = self.database.connect()
        try:
            row = connection.execute(
                "SELECT expires_at FROM suppressions WHERE recipient_key = ? AND suppression_key = ?",
                (recipient_key, suppression_key),
            ).fetchone()
            if row is None:
                return False
            expiry = _parse(row["expires_at"])
            current = _parse(now) if now else datetime.now(timezone.utc)
            if expiry and current and expiry <= current:
                connection.execute(
                    "DELETE FROM suppressions WHERE recipient_key = ? AND suppression_key = ?",
                    (recipient_key, suppression_key),
                )
                connection.commit()
                return False
            return True
        finally:
            self.database.close(connection)

    def record(self, recipient_key: str, suppression_key: str, reason: str,
               expires_at: str | None = None) -> None:
        now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        connection = self.database.connect()
        try:
            connection.execute(
                "INSERT INTO suppressions (recipient_key, suppression_key, reason, expires_at, created_at) "
                "VALUES (?, ?, ?, ?, ?) ON CONFLICT(recipient_key, suppression_key) DO UPDATE SET "
                "reason=excluded.reason, expires_at=excluded.expires_at",
                (recipient_key, suppression_key, reason, expires_at, now),
            )
            connection.commit()
        finally:
            self.database.close(connection)
