"""Provider-independent synchronous generation interface."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


class ProviderError(RuntimeError):
    """A bounded provider failure safe to fall back from."""


class ProviderConfigurationError(ProviderError):
    """Provider configuration is incomplete or invalid."""


class ProviderTimeout(ProviderError):
    """The provider exceeded the configured request budget."""


@dataclass(frozen=True)
class ProviderResponse:
    text: str
    provider: str
    latency_ms: float


class LLMProvider(Protocol):
    name: str

    def generate_json(self, system_prompt: str, user_prompt: str) -> ProviderResponse:
        """Return a JSON candidate or raise a bounded ProviderError."""
