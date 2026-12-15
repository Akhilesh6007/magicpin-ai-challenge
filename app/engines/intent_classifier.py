"""Rule-first classifier for English, Hindi and Hinglish merchant replies."""

from dataclasses import dataclass
from enum import StrEnum
import re


class IntentLabel(StrEnum):
    ACCEPT = "ACCEPT"
    REJECT = "REJECT"
    OPT_OUT = "OPT_OUT"
    DEFER = "DEFER"
    AUTO_REPLY = "AUTO_REPLY"
    INFORMATION_REQUEST = "INFORMATION_REQUEST"
    CLARIFICATION = "CLARIFICATION"
    ONBOARDING_INTENT = "ONBOARDING_INTENT"
    CAMPAIGN_INTENT = "CAMPAIGN_INTENT"
    OFFER_INTENT = "OFFER_INTENT"
    BOOKING_INTENT = "BOOKING_INTENT"
    HOSTILE = "HOSTILE"
    OFF_TOPIC = "OFF_TOPIC"
    UNCERTAIN = "UNCERTAIN"


@dataclass(frozen=True)
class IntentResult:
    label: IntentLabel
    confidence: float
    evidence: tuple[str, ...] = ()


def classify(
    message: str, previous_outbound: str | None = None, pending_action: str | None = None
) -> IntentResult:
    text = " ".join(message.casefold().split())
    if re.search(
        r"\b(stop|unsubscribe|remove me|do not message|message mat karo|band karo)\b|बंद करो", text
    ):
        return IntentResult(IntentLabel.OPT_OUT, 0.99, ("explicit opt-out",))
    if re.search(r"\b(abuse|idiot|stupid|shut up|fraud|scam)\b", text):
        return IntentResult(IntentLabel.HOSTILE, 0.95, ("hostile language",))
    if re.search(r"\b(not interested|no thanks|don't want|nahi chahiye|नहीं चाहिए)\b", text):
        return IntentResult(IntentLabel.REJECT, 0.96, ("explicit rejection",))
    if re.search(r"\b(not now|later|maybe later|baad mein|abhi nahi)\b", text):
        return IntentResult(IntentLabel.DEFER, 0.94, ("defer phrase",))
    if "?" in text or re.search(
        r"\b(how much|what is|what's|kaise|kitna|details|gst|price|cost|explain)\b", text
    ):
        return IntentResult(IntentLabel.INFORMATION_REQUEST, 0.9, ("question or detail request",))
    if re.search(r"\b(join|register|list|onboard|sign up)\b.*\b(magicpin|platform|here)\b", text):
        return IntentResult(IntentLabel.ONBOARDING_INTENT, 0.9, ("onboarding phrase",))
    if re.search(r"\b(campaign|advertis|promotion|post|gbp)\b", text):
        return IntentResult(IntentLabel.CAMPAIGN_INTENT, 0.86, ("campaign phrase",))
    if re.search(r"\b(offer|discount|coupon|deal)\b", text):
        return IntentResult(IntentLabel.OFFER_INTENT, 0.86, ("offer phrase",))
    if re.search(r"\b(book|booking|appointment|slot|schedule)\b", text):
        return IntentResult(IntentLabel.BOOKING_INTENT, 0.86, ("booking phrase",))
    if re.search(r"\b(yes|yeah|yep|okay|ok|sure|go ahead|proceed|let'?s do|kar do|haan)\b", text):
        return IntentResult(IntentLabel.ACCEPT, 0.82, ("explicit acceptance",))
    if re.search(r"\b(gst|tax filing|ca filing|legal advice|lawsuit)\b", text):
        return IntentResult(
            IntentLabel.OFF_TOPIC, 0.92, ("outside Vera merchant engagement scope",)
        )
    if re.search(r"thank you for contacting|team will respond|automated message|auto.?reply", text):
        return IntentResult(IntentLabel.AUTO_REPLY, 0.96, ("canned business auto-reply",))
    if re.search(r"\b(hello|hi|thanks|thank you)\b", text) and len(text.split()) <= 5:
        return IntentResult(IntentLabel.AUTO_REPLY, 0.72, ("generic greeting",))
    return IntentResult(IntentLabel.UNCERTAIN, 0.35, ())


class IntentClassifier:
    def classify(
        self, message: str, previous_outbound: str | None = None, pending_action: str | None = None
    ) -> IntentResult:
        return classify(message, previous_outbound, pending_action)
