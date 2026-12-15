"""Environment settings; no secret values are logged."""
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')
    app_name: str = 'Vera Merchant AI Assistant'
    app_env: str = 'development'
    app_version: str = '0.1.0'
    host: str = '127.0.0.1'
    port: int = Field(default=8080, ge=1, le=65535)
    log_level: str = 'INFO'
    database_path: str = './data/vera.db'
    llm_provider: str = 'mock'
    llm_model: str = ''
    llm_api_key: SecretStr = SecretStr('')
    gemini_api_key: SecretStr = SecretStr('')
    llm_temperature: float = 0
    llm_timeout_seconds: float = Field(default=8, gt=0)
    request_deadline_seconds: float = Field(default=25, gt=0)
    max_actions_per_tick: int = Field(default=20, ge=1)
    team_name: str = ''
    team_members: str = ''
    contact_email: str = ''
    submitted_at: str = ''

    @property
    def effective_llm_api_key(self) -> str:
        """Prefer the generic key, then support legacy GEMINI_API_KEY."""
        configured = self.llm_api_key.get_secret_value()
        return configured or self.gemini_api_key.get_secret_value()
