"""Expiry checks always use the simulated tick timestamp."""

from datetime import datetime, timezone


def parse_timestamp(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return None


def is_expired(trigger: dict, now: str) -> bool:
    expiry = parse_timestamp(trigger.get("expires_at"))
    current = parse_timestamp(now)
    return bool(expiry and current and expiry <= current)
