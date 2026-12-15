"""Strict parsing for model JSON with markdown-wrapper tolerance."""
from __future__ import annotations

import json
import re

from pydantic import BaseModel, ConfigDict, Field


class ResponseParseError(ValueError):
    """Model output was not a valid structured composition."""


class LLMComposition(BaseModel):
    model_config = ConfigDict(extra="ignore")

    body: str = Field(min_length=1, max_length=2000)
    cta: str = Field(min_length=1, max_length=80)
    send_as: str = Field(min_length=1, max_length=40)
    suppression_key: str = Field(min_length=1, max_length=256)
    rationale: str = Field(min_length=1, max_length=500)


def parse_composition(text: str) -> LLMComposition:
    if not text or not text.strip():
        raise ResponseParseError("empty model output")
    cleaned = text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.IGNORECASE | re.DOTALL).strip()
    try:
        value = json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
        if not match:
            raise ResponseParseError("model output is not JSON") from None
        try:
            value = json.loads(match.group(0))
        except json.JSONDecodeError as error:
            raise ResponseParseError("model output contains invalid JSON") from error
    if not isinstance(value, dict):
        raise ResponseParseError("model output must be a JSON object")
    try:
        return LLMComposition.model_validate(value)
    except Exception as error:
        raise ResponseParseError("model output does not match composition schema") from error
