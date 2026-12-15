from datetime import timedelta
from app.policies.trigger_expiry import parse_timestamp


def within_window(last_outbound: str | None, received_at: str, hours: int = 24) -> bool:
    old, current = parse_timestamp(last_outbound), parse_timestamp(received_at)
    return bool(old and current and timedelta(0) <= current - old <= timedelta(hours=hours))
