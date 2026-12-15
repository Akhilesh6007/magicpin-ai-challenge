"""Periodic wake-up endpoint with ranked, consent-aware actions."""

from fastapi import APIRouter, Depends
from app.config import Settings
from app.dependencies import (
    get_action_repository,
    get_context_repository,
    get_llm_provider,
    get_settings,
    get_suppression_repository,
)
from app.llm.base import LLMProvider
from app.repositories.action_repository import ActionRepository
from app.repositories.context_repository import ContextRepository
from app.repositories.suppression_repository import SuppressionRepository
from app.schemas.tick import TickRequest, TickResponse
from app.services.composer_service import ComposerService
from app.services.trigger_service import TriggerService

router = APIRouter()


@router.post("/tick", response_model=TickResponse)
def tick(
    request: TickRequest,
    contexts: ContextRepository = Depends(get_context_repository),
    actions: ActionRepository = Depends(get_action_repository),
    suppressions: SuppressionRepository = Depends(get_suppression_repository),
    settings: Settings = Depends(get_settings),
    provider: LLMProvider = Depends(get_llm_provider),
) -> TickResponse:
    composer = ComposerService()
    result = []
    selected = TriggerService(contexts, suppressions).select(
        request.available_triggers, request.now
    )
    for trigger in selected[: settings.max_actions_per_tick]:
        merchant_id = str(trigger.get("merchant_id"))
        customer_id = trigger.get("customer_id")
        merchant, category, customer = (
            trigger["_merchant"],
            trigger["_category"],
            trigger.get("_customer"),
        )
        composed = composer.compose_with_provider(category, merchant, trigger, customer, provider)
        trigger_id = str(trigger.get("id"))
        conversation_id = f"conv_{customer_id or merchant_id}_{trigger_id}"
        if not actions.claim(
            trigger_id,
            merchant_id,
            customer_id,
            composed["suppression_key"],
            conversation_id=conversation_id,
            pending_action=trigger.get("kind"),
            sent_at=request.now,
        ):
            continue
        result.append(
            {
                "conversation_id": conversation_id,
                "merchant_id": merchant_id,
                "customer_id": customer_id,
                "send_as": composed["send_as"],
                "trigger_id": trigger_id,
                "template_name": composed["template_name"],
                "template_params": composed["template_params"],
                "body": composed["body"],
                "cta": composed["cta"],
                "suppression_key": composed["suppression_key"],
                "rationale": composed["rationale"],
            }
        )
    return TickResponse(actions=result)
