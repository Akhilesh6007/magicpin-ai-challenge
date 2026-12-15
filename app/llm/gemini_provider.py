"""Google GenAI Gemini provider with lazy SDK loading and bounded retries."""
from __future__ import annotations

from time import monotonic

from app.llm.base import ProviderConfigurationError, ProviderError, ProviderResponse, ProviderTimeout


class GeminiProvider:
    name = "gemini"

    def __init__(self, api_key: str, model: str, temperature: float = 0.0,
                 timeout_seconds: float = 8.0, max_attempts: int = 2) -> None:
        if not api_key:
            raise ProviderConfigurationError("LLM_API_KEY or GEMINI_API_KEY is required for Gemini")
        if not model:
            raise ProviderConfigurationError("LLM_MODEL is required for Gemini")
        self.model = model
        self.temperature = temperature
        self.timeout_seconds = timeout_seconds
        self.max_attempts = max(1, min(max_attempts, 2))
        try:
            from google import genai
            from google.genai import types
        except ImportError as error:  # pragma: no cover
            raise ProviderConfigurationError("google-genai is not installed") from error
        self._types = types
        self._client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=int(timeout_seconds * 1000)),
        )

    def generate_json(self, system_prompt: str, user_prompt: str) -> ProviderResponse:
        started = monotonic()
        config = self._types.GenerateContentConfig(
            system_instruction=system_prompt,
            temperature=self.temperature,
            response_mime_type="application/json",
            max_output_tokens=700,
        )
        last_error: Exception | None = None
        for attempt in range(self.max_attempts):
            if monotonic() - started >= self.timeout_seconds:
                raise ProviderTimeout("Gemini request deadline exhausted")
            try:
                response = self._client.models.generate_content(
                    model=self.model, contents=user_prompt, config=config
                )
                text = getattr(response, "text", None)
                if not text:
                    raise ProviderError("Gemini returned an empty response")
                return ProviderResponse(text, self.name, (monotonic() - started) * 1000)
            except TimeoutError as error:
                last_error = error
                if attempt + 1 == self.max_attempts:
                    raise ProviderTimeout("Gemini request timed out") from error
            except Exception as error:  # SDK exception types vary by transport.
                last_error = error
                if attempt + 1 == self.max_attempts:
                    raise ProviderError(f"Gemini generation failed: {type(error).__name__}") from error
        raise ProviderError("Gemini generation failed") from last_error
