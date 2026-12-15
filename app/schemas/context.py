"""Validated context-push contract from the official testing brief."""
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


ContextScope = Literal["category", "merchant", "customer", "trigger"]


class ContextPush(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scope: ContextScope
    context_id: str = Field(min_length=1, max_length=256)
    version: int = Field(ge=1)
    payload: dict[str, Any]
    delivered_at: str = Field(min_length=1, max_length=80)


class ContextAccepted(BaseModel):
    accepted: bool = True
    ack_id: str
    stored_at: str


class ContextConflict(BaseModel):
    accepted: bool = False
    reason: Literal["stale_version"]
    current_version: int
