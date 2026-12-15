from app.engines.decision_engine import eligible_triggers
from app.policies.suppression import recipient_key


class TriggerService:
    def __init__(self, contexts, suppressions=None):
        self.contexts, self.suppressions = contexts, suppressions

    def select(self, trigger_ids: list[str], now: str) -> list[dict]:
        rows = [self.contexts.get("trigger", item) for item in dict.fromkeys(trigger_ids)]
        rows = [row for row in rows if row]

        def suppressed(trigger, merchant_id, customer_id, timestamp):
            if not self.suppressions:
                return False
            key = recipient_key(merchant_id, customer_id)
            return self.suppressions.is_suppressed(
                key, trigger.get("suppression_key", ""), timestamp
            ) or self.suppressions.is_suppressed(key, "optout", timestamp)

        return eligible_triggers(rows, self.contexts.get, now, suppressed)
