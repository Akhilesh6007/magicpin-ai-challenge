"""Conversation reply request and response contracts."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ReplyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    conversation_id: str = Field(min_length=1, max_length=256)
    merchant_id: str | None = Field(default=None, max_length=256)
    customer_id: str | None = Field(default=None, max_length=256)
    from_role: Literal["merchant", "customer"]
    message: str = Field(min_length=1, max_length=10000)
    received_at: str = Field(min_length=1, max_length=80)
    turn_number: int = Field(ge=1)


class ReplyResponse(BaseModel):
    action: Literal["send", "wait", "end"]
    body: str | None = None
    cta: str | None = None
    wait_seconds: int | None = Field(default=None, ge=1)
    rationale: str

    @model_validator(mode="after")
    def validate_action(self):
        if self.action == "send" and (not self.body or not self.cta):
            raise ValueError("send responses require body and cta")
        if self.action == "wait" and self.wait_seconds is None:
            raise ValueError("wait responses require wait_seconds")
        if self.action != "send" and self.body is not None:
            raise ValueError("only send responses may include body")
        if self.action != "wait" and self.wait_seconds is not None:
            raise ValueError("only wait responses may include wait_seconds")
        return self
