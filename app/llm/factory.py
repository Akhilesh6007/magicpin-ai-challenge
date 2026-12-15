"""Central provider selection; construction never contacts a provider in mock mode."""
from app.config import Settings
from app.llm.base import LLMProvider, ProviderConfigurationError
from app.llm.fallback import FallbackProvider
from app.llm.gemini_provider import GeminiProvider
from app.llm.mock_provider import MockProvider


def create_provider(settings: Settings) -> LLMProvider:
    provider = settings.llm_provider.lower().strip()
    if provider == "mock":
        return MockProvider()
    if provider == "gemini":
        try:
            return GeminiProvider(settings.effective_llm_api_key, settings.llm_model,
                                  settings.llm_temperature, settings.llm_timeout_seconds)
        except ProviderConfigurationError:
            return FallbackProvider()
    return FallbackProvider()
