"""Deterministic provider for repeatable tests and offline development."""
from __future__ import annotations

import json
from time import monotonic

from app.llm.base import ProviderResponse


class MockProvider:
    name = "mock"

    def __init__(self, response: dict | None = None) -> None:
        self.response = response or {
            "body": "The configured mock provider has no live generation; use grounded fallback.",
            "cta": "none",
            "send_as": "vera",
            "suppression_key": "",
            "rationale": "deterministic mock response",
        }

    def generate_json(self, system_prompt: str, user_prompt: str) -> ProviderResponse:
        started = monotonic()
        return ProviderResponse(json.dumps(self.response, ensure_ascii=False), self.name,
                                (monotonic() - started) * 1000)
