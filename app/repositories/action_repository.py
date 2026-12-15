"""Persistent deduplication for proactive tick actions."""
from __future__ import annotations

from app.db.connection import Database
from app.repositories.context_repository import utc_now


class ActionRepository:
    def __init__(self, database: Database) -> None:
        self.database = database

    def claim(self, trigger_id: str, merchant_id: str, customer_id: str | None,
              suppression_key: str, *, conversation_id: str | None = None,
              pending_action: str | None = None, sent_at: str | None = None) -> bool:
        customer_key = customer_id or ""
        action_key = "|".join((trigger_id, merchant_id, customer_key, suppression_key))
        connection = self.database.connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            cursor = connection.execute(
                "INSERT OR IGNORE INTO actions "
                "(action_key, trigger_id, merchant_id, customer_key, suppression_key, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (action_key, trigger_id, merchant_id, customer_key, suppression_key, utc_now()),
            )
            if cursor.rowcount == 1 and conversation_id:
                now = utc_now()
                connection.execute(
                    "INSERT OR IGNORE INTO conversations "
                    "(conversation_id, merchant_id, customer_id, originating_trigger_id, state, "
                    "pending_action, last_outbound_at, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (conversation_id, merchant_id, customer_id, trigger_id, "AWAITING_REPLY",
                     pending_action, sent_at or now, now, now),
                )
            connection.commit()
            return cursor.rowcount == 1
        except Exception:
            connection.rollback()
            raise
        finally:
            self.database.close(connection)
