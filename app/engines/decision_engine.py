from app.engines.trigger_ranker import rank
from app.knowledge.context_builder import build_context, ContextIntegrityError
from app.policies.consent import customer_eligible
from app.policies.trigger_expiry import is_expired


def eligible_triggers(
    trigger_records: list[dict], context_getter, now: str, suppression_getter=None
) -> list[dict]:
    candidates = []
    seen = set()
    for raw in trigger_records:
        trigger = raw.get("payload", raw)
        trigger_id = str(trigger.get("id") or raw.get("context_id") or "")
        if not trigger_id or trigger_id in seen or is_expired(trigger, now):
            continue
        seen.add(trigger_id)
        merchant_id = trigger.get("merchant_id")
        merchant_row = context_getter("merchant", merchant_id) if merchant_id else None
        if not merchant_row:
            continue
        merchant = merchant_row.get("payload", merchant_row)
        merchant_preferences = merchant.get("preferences", {}) or {}
        if (
            merchant.get("opted_out")
            or merchant.get("outreach_opt_out")
            or merchant_preferences.get("outreach_opt_out")
        ):
            continue
        category_row = context_getter("category", merchant.get("category_slug"))
        if not category_row:
            continue
        customer = None
        if trigger.get("scope") == "customer":
            customer_row = context_getter("customer", trigger.get("customer_id"))
            if not customer_row:
                continue
            customer = customer_row.get("payload", customer_row)
            if not customer_eligible(customer, merchant, trigger):
                continue
        if suppression_getter and suppression_getter(
            trigger, merchant_id, trigger.get("customer_id"), now
        ):
            continue
        try:
            build_context(
                category_row.get("payload", category_row), merchant, trigger, customer, strict=True
            )
        except ContextIntegrityError:
            continue
        candidates.append(
            {
                **trigger,
                "_category": category_row.get("payload", category_row),
                "_merchant": merchant,
                "_customer": customer,
            }
        )
    return rank(candidates, now)
