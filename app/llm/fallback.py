"""Safe fallback boundary for provider, parsing and grounding failures."""
from __future__ import annotations

from app.llm.base import ProviderResponse
from app.llm.mock_provider import MockProvider


class FallbackProvider:
    name = "fallback"

    def __init__(self) -> None:
        self._mock = MockProvider({
            "body": "I can prepare a grounded next step from the supplied context.",
            "cta": "open_ended",
            "send_as": "vera",
            "suppression_key": "",
            "rationale": "provider unavailable; deterministic safe fallback",
        })

    def generate_json(self, system_prompt: str, user_prompt: str) -> ProviderResponse:
        response = self._mock.generate_json(system_prompt, user_prompt)
        return ProviderResponse(response.text, self.name, response.latency_ms)
