"""Application dependency construction."""
from functools import lru_cache
from app.config import Settings
from app.db.connection import Database
from app.repositories.context_repository import ContextRepository
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.action_repository import ActionRepository
from app.repositories.suppression_repository import SuppressionRepository
from app.llm.factory import create_provider


@lru_cache
def get_settings() -> Settings:
    return Settings()


@lru_cache
def get_database() -> Database:
    settings = get_settings()
    return Database(settings.database_path)


@lru_cache
def get_context_repository() -> ContextRepository:
    return ContextRepository(get_database())


@lru_cache
def get_conversation_repository() -> ConversationRepository:
    return ConversationRepository(get_database())


@lru_cache
def get_action_repository() -> ActionRepository:
    return ActionRepository(get_database())

@lru_cache
def get_suppression_repository() -> SuppressionRepository:
    return SuppressionRepository(get_database())


@lru_cache
def get_llm_provider():
    return create_provider(get_settings())
