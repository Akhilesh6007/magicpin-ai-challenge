from enum import StrEnum
from app.engines.intent_classifier import IntentLabel


class ConversationState(StrEnum):
    IDLE = "IDLE"
    TRIGGERED = "TRIGGERED"
    AWAITING_REPLY = "AWAITING_REPLY"
    QUALIFYING = "QUALIFYING"
    ACTION_DRAFTED = "ACTION_DRAFTED"
    DEFERRED = "DEFERRED"
    AUTO_REPLY_DETECTED = "AUTO_REPLY_DETECTED"
    ENDED = "ENDED"


def transition(
    state: str,
    intent: IntentLabel | str,
    pending_action: str | None = None,
    auto_reply: bool = False,
) -> ConversationState:
    if auto_reply:
        return ConversationState.AUTO_REPLY_DETECTED
    label = str(intent)
    if label == IntentLabel.OPT_OUT or label == IntentLabel.REJECT or label == IntentLabel.HOSTILE:
        return ConversationState.ENDED
    if label == IntentLabel.DEFER:
        return ConversationState.DEFERRED
    if label in {
        IntentLabel.ACCEPT,
        IntentLabel.ONBOARDING_INTENT,
        IntentLabel.CAMPAIGN_INTENT,
        IntentLabel.OFFER_INTENT,
        IntentLabel.BOOKING_INTENT,
    }:
        return ConversationState.ACTION_DRAFTED
    if label in {IntentLabel.INFORMATION_REQUEST, IntentLabel.CLARIFICATION, IntentLabel.UNCERTAIN}:
        return ConversationState.QUALIFYING
    return (
        ConversationState.ENDED
        if state == ConversationState.AUTO_REPLY_DETECTED
        else ConversationState.AWAITING_REPLY
    )


class ConversationStateMachine:
    def transition(
        self,
        state: str,
        intent: IntentLabel | str,
        pending_action: str | None = None,
        auto_reply: bool = False,
    ) -> ConversationState:
        return transition(state, intent, pending_action, auto_reply)
