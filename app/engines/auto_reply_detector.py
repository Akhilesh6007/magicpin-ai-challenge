from dataclasses import dataclass
import re


@dataclass(frozen=True)
class AutoReplyResult:
    detected: bool
    confidence: float
    evidence: tuple[str, ...] = ()


def _norm(value: str) -> str:
    return re.sub(r"\s+", " ", value.casefold()).strip()


def detect(
    message: str, history: list[str] | None = None, preceding_outbound: str | None = None
) -> AutoReplyResult:
    normalized = _norm(message)
    same = sum(_norm(item) == normalized for item in (history or []))
    business_canned = bool(
        re.search(r"thank you for contacting|team will respond|automated message", normalized)
    )
    canned = normalized in {
        "hi",
        "hello",
        "thanks",
        "thank you",
        "ok",
        "okay",
        "received",
        "noted",
    }
    if same >= 2:
        return AutoReplyResult(True, 0.99, ("same normalized message repeated",))
    if business_canned:
        return AutoReplyResult(True, 0.96, ("canned business auto-reply",))
    if canned and not preceding_outbound:
        return AutoReplyResult(True, 0.75, ("generic canned response",))
    return AutoReplyResult(False, 0.05, ())


class AutoReplyDetector:
    def detect(
        self, message: str, history: list[str] | None = None, preceding_outbound: str | None = None
    ) -> AutoReplyResult:
        return detect(message, history, preceding_outbound)
