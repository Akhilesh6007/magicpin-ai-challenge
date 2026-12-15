"""Deterministic, explainable trigger ranking."""

from app.policies.trigger_expiry import parse_timestamp


def score(trigger: dict, now: str) -> float:
    payload = trigger.get("payload", {}) or {}
    value = float(trigger.get("urgency", 0)) * 10
    if trigger.get("source") == "internal":
        value += 2
    if payload.get("is_imminent"):
        value += 5
    days = payload.get("days_remaining")
    if isinstance(days, (int, float)):
        value += max(0, 10 - min(10, days))
    if payload.get("is_expected_seasonal"):
        value -= 1
    expiry, current = parse_timestamp(trigger.get("expires_at")), parse_timestamp(now)
    if expiry and current:
        remaining = (expiry - current).total_seconds() / 86400
        value += max(0, 7 - remaining)
    return round(value, 4)


def rank(candidates: list[dict], now: str) -> list[dict]:
    ranked = [{**item, "rank_score": score(item, now)} for item in candidates]
    return sorted(ranked, key=lambda item: (-item["rank_score"], str(item.get("id", ""))))


class TriggerRanker:
    def score(self, trigger: dict, now: str) -> float:
        return score(trigger, now)

    def rank(self, candidates: list[dict], now: str) -> list[dict]:
        return rank(candidates, now)
