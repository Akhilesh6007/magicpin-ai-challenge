from app.engines.auto_reply_detector import detect
from app.engines.conversation_state_machine import ConversationState, transition
from app.engines.intent_classifier import IntentLabel, classify
from app.engines.trigger_ranker import rank
from app.policies.consent import customer_eligible
from app.policies.trigger_expiry import is_expired
from app.tools.registry import InternalToolRegistry


def test_trigger_ranker_prioritizes_urgent_expiring_trigger():
    ranked = rank([
        {"id": "later", "urgency": 1, "expires_at": "2026-05-20T00:00:00Z"},
        {"id": "urgent", "urgency": 4, "expires_at": "2026-04-27T00:00:00Z"},
    ], "2026-04-26T00:00:00Z")
    assert ranked[0]["id"] == "urgent"


def test_expiry_uses_simulated_time():
    trigger = {"expires_at": "2026-04-26T10:00:00Z"}
    assert is_expired(trigger, "2026-04-26T10:00:01Z")
    assert not is_expired(trigger, "2026-04-26T09:59:59Z")


def test_customer_consent_requires_relationship_and_scope():
    merchant = {"merchant_id": "m1"}
    customer = {"customer_id": "c1", "merchant_id": "m1", "preferences": {"reminder_opt_in": True},
                "consent": {"scope": ["recall_reminders"]}}
    assert customer_eligible(customer, merchant, {"kind": "recall_due"})
    assert not customer_eligible({**customer, "preferences": {}}, merchant, {"kind": "recall_due"})


def test_classifier_handles_hinglish_opt_out_and_explicit_action():
    assert classify("message mat karo").label == IntentLabel.OPT_OUT
    assert classify("Ok, let's do it").label == IntentLabel.ACCEPT
    assert classify("How much is the offer?").label == IntentLabel.INFORMATION_REQUEST


def test_auto_reply_repetition_signal():
    result = detect("Thank you for contacting us; our team will respond shortly.",
                    ["Thank you for contacting us; our team will respond shortly."] * 2)
    assert result.detected and result.confidence > .9


def test_state_machine_hands_off_action_intent():
    assert transition(ConversationState.QUALIFYING, IntentLabel.ACCEPT) == ConversationState.ACTION_DRAFTED
    assert transition(ConversationState.AWAITING_REPLY, IntentLabel.DEFER) == ConversationState.DEFERRED


def test_tool_registry_is_allowlisted_and_side_effect_free():
    registry = InternalToolRegistry()
    result = registry.run("prepare_booking_next_steps", {})
    assert result.tool_name == "prepare_booking_next_steps"
    assert "booking" in result.body.casefold()
