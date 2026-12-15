"""Periodic tick request and action response contracts."""
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class TickRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    now: str = Field(min_length=1, max_length=80)
    available_triggers: list[str] = Field(default_factory=list, max_length=100)


class TickAction(BaseModel):
    conversation_id: str
    merchant_id: str
    customer_id: str | None = None
    send_as: Literal["vera", "merchant_on_behalf"]
    trigger_id: str
    template_name: str
    template_params: list[Any] = Field(default_factory=list)
    body: str = Field(min_length=1)
    cta: str
    suppression_key: str
    rationale: str


class TickResponse(BaseModel):
    actions: list[TickAction] = Field(default_factory=list, max_length=20)
