"""Challenge entry points and deterministic mock composer."""
from app.main import app
from app.services.composer_service import ComposerService

__all__ = ['app', 'compose']


def compose(category: dict, merchant: dict, trigger: dict,
            customer: dict | None = None) -> dict:
    """Compose a grounded message without making a live provider call."""
    result = ComposerService().compose(category, merchant, trigger, customer)
    return {field: result[field] for field in
            ("body", "cta", "send_as", "suppression_key", "rationale")}
