"""Persistent, recipient-scoped conversation and turn operations."""
from __future__ import annotations

from datetime import datetime, timezone
import json

from app.db.connection import Database


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


class ConversationNotFound(LookupError):
    pass


class ConversationOwnershipError(ValueError):
    pass


class DuplicateTurn(ValueError):
    pass


class ConversationRepository:
    def __init__(self, database: Database) -> None:
        self.database = database

    def create_outbound(self, conversation_id: str, merchant_id: str, customer_id: str | None,
                        trigger_id: str, pending_action: str, sent_at: str) -> None:
        now = utc_now()
        connection = self.database.connect()
        try:
            connection.execute(
                "INSERT OR IGNORE INTO conversations "
                "(conversation_id, merchant_id, customer_id, originating_trigger_id, state, "
                "pending_action, last_outbound_at, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (conversation_id, merchant_id, customer_id, trigger_id, "AWAITING_REPLY",
                 pending_action, sent_at, now, now),
            )
            connection.commit()
        finally:
            self.database.close(connection)

    def get(self, conversation_id: str) -> dict | None:
        connection = self.database.connect()
        try:
            row = connection.execute(
                "SELECT * FROM conversations WHERE conversation_id = ?", (conversation_id,)
            ).fetchone()
            if row is None:
                return None
            turns = connection.execute(
                "SELECT turn_number, from_role, body, received_at, created_at FROM conversation_turns "
                "WHERE conversation_id = ? ORDER BY turn_number", (conversation_id,)
            ).fetchall()
            result = dict(row)
            result["turns"] = [dict(turn) for turn in turns]
            return result
        finally:
            self.database.close(connection)

    def record_inbound(self, conversation_id: str, merchant_id: str | None,
                       customer_id: str | None, turn_number: int, from_role: str,
                       body: str, received_at: str) -> bool:
        now = utc_now()
        connection = self.database.connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            conversation = connection.execute(
                "SELECT merchant_id, customer_id FROM conversations WHERE conversation_id = ?",
                (conversation_id,),
            ).fetchone()
            if conversation is None:
                raise ConversationNotFound(conversation_id)
            if merchant_id is not None and merchant_id != conversation["merchant_id"]:
                raise ConversationOwnershipError("merchant does not own conversation")
            if customer_id != conversation["customer_id"]:
                raise ConversationOwnershipError("customer does not own conversation")
            existing = connection.execute(
                "SELECT from_role, body FROM conversation_turns WHERE conversation_id = ? AND turn_number = ?",
                (conversation_id, turn_number),
            ).fetchone()
            if existing:
                if (existing["from_role"], existing["body"]) == (from_role, body):
                    connection.rollback()
                    return False
                raise DuplicateTurn("turn_number already contains a different message")
            connection.execute(
                "INSERT INTO conversation_turns "
                "(conversation_id, turn_number, from_role, body, received_at, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (conversation_id, turn_number, from_role, body, received_at, now),
            )
            connection.execute(
                "UPDATE conversations SET last_inbound_at = ?, turn_number = MAX(turn_number, ?), updated_at = ? "
                "WHERE conversation_id = ?", (received_at, turn_number, now, conversation_id)
            )
            connection.commit()
            return True
        except Exception:
            connection.rollback()
            raise
        finally:
            self.database.close(connection)

    def update_state(self, conversation_id: str, state: str, *, intent: str | None = None,
                     pending_action: str | None = None, deferred_until: str | None = None,
                     auto_reply_evidence: list[str] | None = None, ended: bool = False) -> None:
        fields = ["state = ?", "updated_at = ?"]
        values: list = [state, utc_now()]
        if intent is not None:
            fields.append("detected_intent = ?")
            values.append(intent)
        if pending_action is not None:
            fields.append("pending_action = ?")
            values.append(pending_action)
        if deferred_until is not None:
            fields.append("deferred_until = ?")
            values.append(deferred_until)
        if auto_reply_evidence is not None:
            fields.append("auto_reply_evidence = ?")
            values.append(json.dumps(auto_reply_evidence, ensure_ascii=False))
        if ended:
            fields.append("ended_at = ?")
            values.append(utc_now())
        values.append(conversation_id)
        connection = self.database.connect()
        try:
            connection.execute(f"UPDATE conversations SET {', '.join(fields)} WHERE conversation_id = ?", values)
            connection.commit()
        finally:
            self.database.close(connection)

    def recent_messages(self, conversation_id: str, limit: int = 6) -> list[str]:
        connection = self.database.connect()
        try:
            rows = connection.execute(
                "SELECT body FROM conversation_turns WHERE conversation_id = ? "
                "ORDER BY turn_number DESC LIMIT ?", (conversation_id, limit)
            ).fetchall()
            return [str(row["body"]) for row in rows]
        finally:
            self.database.close(connection)
