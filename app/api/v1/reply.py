"""Persistent, adaptive conversation reply routing."""

from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException
from app.dependencies import get_conversation_repository, get_suppression_repository
from app.engines.auto_reply_detector import detect
from app.engines.conversation_state_machine import transition
from app.engines.intent_classifier import IntentLabel, classify
from app.policies.suppression import recipient_key
from app.repositories.conversation_repository import (
    ConversationNotFound,
    ConversationOwnershipError,
    ConversationRepository,
    DuplicateTurn,
)
from app.repositories.suppression_repository import SuppressionRepository
from app.schemas.reply import ReplyRequest, ReplyResponse
from app.tools.registry import InternalToolRegistry

router = APIRouter()


def _deferred_until(received_at: str) -> str:
    value = datetime.fromisoformat(received_at.replace("Z", "+00:00")) + timedelta(minutes=30)
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _tool_name(pending: str | None, label: IntentLabel) -> str:
    if label == IntentLabel.ONBOARDING_INTENT:
        return "prepare_onboarding_next_steps"
    if label == IntentLabel.CAMPAIGN_INTENT:
        return "draft_marketing_campaign"
    if label == IntentLabel.OFFER_INTENT:
        return "prepare_offer_recommendation"
    if label == IntentLabel.BOOKING_INTENT:
        return "prepare_booking_next_steps"
    return {
        "active_planning_intent": "draft_marketing_campaign",
        "research_digest": "summarize_research",
        "recall_due": "draft_customer_reminder",
        "appointment_tomorrow": "prepare_booking_next_steps",
        "trial_followup": "prepare_booking_next_steps",
        "chronic_refill_due": "prepare_patient_education",
    }.get(pending or "", "draft_marketing_campaign")


@router.post("/reply", response_model=ReplyResponse)
def reply(
    request: ReplyRequest,
    repository: ConversationRepository = Depends(get_conversation_repository),
    suppressions: SuppressionRepository = Depends(get_suppression_repository),
) -> ReplyResponse:
    conversation = repository.get(request.conversation_id)
    if conversation is None:
        # Keep the official endpoint useful for an inbound-first conversation while
        # still persisting ownership before accepting the turn.
        repository.create_outbound(
            request.conversation_id,
            request.merchant_id or "unknown",
            request.customer_id,
            "reply_bootstrap",
            "conversation",
            request.received_at,
        )
        conversation = repository.get(request.conversation_id)
    if conversation.get("state") == "ENDED":
        return ReplyResponse(
            action="end", rationale="Conversation is already ended; no further action emitted"
        )
    previous = [str(turn["body"]) for turn in conversation.get("turns", [])]
    intent = classify(
        request.message, previous[-1] if previous else None, conversation.get("pending_action")
    )
    auto = detect(request.message, previous, previous[-1] if previous else None)
    try:
        inserted = repository.record_inbound(
            request.conversation_id,
            request.merchant_id,
            request.customer_id,
            request.turn_number,
            request.from_role,
            request.message,
            request.received_at,
        )
    except ConversationNotFound as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except (ConversationOwnershipError, DuplicateTurn, ValueError) as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    if not inserted:
        return ReplyResponse(
            action="end",
            rationale="Duplicate delivery was already recorded; no second action was emitted",
        )
    if auto.detected:
        same_count = sum(
            " ".join(str(item).casefold().split()) == " ".join(request.message.casefold().split())
            for item in previous
        )
        if not previous and " ".join(request.message.casefold().split()) in {
            "hi",
            "hello",
            "thanks",
            "thank you",
            "ok",
            "okay",
            "received",
            "noted",
        }:
            repository.update_state(
                request.conversation_id,
                "ENDED",
                intent=IntentLabel.AUTO_REPLY,
                auto_reply_evidence=list(auto.evidence),
                ended=True,
            )
            return ReplyResponse(
                action="end",
                rationale="Generic greeting without a trigger context was safely closed",
            )
        if same_count == 0:
            repository.update_state(
                request.conversation_id,
                "AUTO_REPLY_DETECTED",
                intent=IntentLabel.AUTO_REPLY,
                auto_reply_evidence=list(auto.evidence),
            )
            return ReplyResponse(
                action="send",
                body="Looks like an auto-reply 🙂 When the owner sees this, just reply 'Yes' to continue.",
                cta="binary_yes_no",
                rationale="Detected a canned auto-reply; prompted the owner once without advancing intent",
            )
        if same_count == 1:
            repository.update_state(
                request.conversation_id,
                "AUTO_REPLY_DETECTED",
                intent=IntentLabel.AUTO_REPLY,
                auto_reply_evidence=list(auto.evidence),
            )
            return ReplyResponse(
                action="wait",
                wait_seconds=14400,
                rationale="Repeated canned auto-reply detected; backing off four hours for the owner",
            )
        repository.update_state(
            request.conversation_id,
            "AUTO_REPLY_DETECTED",
            intent=IntentLabel.AUTO_REPLY,
            auto_reply_evidence=list(auto.evidence),
        )
        return ReplyResponse(
            action="end",
            rationale="Repeated or canned auto-reply detected; conversation safely closed",
        )
    if intent.label == IntentLabel.OPT_OUT:
        suppressions.record(
            recipient_key(request.merchant_id, request.customer_id), "optout", "explicit_opt_out"
        )
        repository.update_state(request.conversation_id, "ENDED", intent=intent.label, ended=True)
        return ReplyResponse(action="end", rationale="Explicit opt-out recorded for this recipient")
    next_state = transition(
        conversation.get("state", "AWAITING_REPLY"),
        intent.label,
        conversation.get("pending_action"),
    )
    if next_state.value == "ENDED":
        repository.update_state(request.conversation_id, "ENDED", intent=intent.label, ended=True)
        return ReplyResponse(
            action="end",
            rationale="Recipient declined or used hostile language; no further outreach",
        )
    if intent.label == IntentLabel.OFF_TOPIC:
        repository.update_state(request.conversation_id, "QUALIFYING", intent=intent.label)
        return ReplyResponse(
            action="send",
            body="I’ll leave that to your CA. Coming back to the original Vera task, which supplied detail should we handle first?",
            cta="open_ended",
            rationale="Out-of-scope request was redirected politely to the originating merchant task",
        )
    if next_state.value == "DEFERRED":
        repository.update_state(
            request.conversation_id,
            "DEFERRED",
            intent=intent.label,
            deferred_until=_deferred_until(request.received_at),
        )
        return ReplyResponse(
            action="wait", wait_seconds=1800, rationale="Recipient asked to continue later"
        )
    if next_state.value == "ACTION_DRAFTED":
        tool = InternalToolRegistry().run(
            _tool_name(conversation.get("pending_action"), intent.label), {}
        )
        repository.update_state(request.conversation_id, "ACTION_DRAFTED", intent=intent.label)
        return ReplyResponse(
            action="send",
            body=tool.body,
            cta=tool.cta,
            rationale=f"Explicit {intent.label.value.lower()} intent handed to allowlisted {tool.tool_name}",
        )
    repository.update_state(request.conversation_id, "QUALIFYING", intent=intent.label)
    body = (
        "Thanks — I can help with that. Which specific detail would you like me to confirm first?"
    )
    if intent.label == IntentLabel.INFORMATION_REQUEST:
        body = "I can confirm the supplied details and prepare the next step. Which item should I clarify first?"
    return ReplyResponse(
        action="send",
        body=body,
        cta="open_ended",
        rationale="Adaptive clarification keeps the conversation grounded without repeating the prior outbound",
    )
