"""Conservative consent policy for customer outreach."""

REQUIRED_SCOPES = {
    "recall_due": {"recall_reminders"},
    "appointment_tomorrow": {"appointment_reminders"},
    "trial_followup": {"appointment_reminders"},
    "wedding_package_followup": {"bridal_package_followup"},
    "chronic_refill_due": {"refill_reminders"},
    "customer_lapsed_hard": {"promotional_offers"},
    "customer_lapsed_soft": {"promotional_offers"},
    "match_night_special": {"match_night_specials"},
}


def customer_eligible(customer: dict | None, merchant: dict, trigger: dict) -> bool:
    if not customer or customer.get("merchant_id") != merchant.get("merchant_id"):
        return False
    prefs = customer.get("preferences", {}) or {}
    if prefs.get("reminder_opt_in") is not True:
        return False
    required = REQUIRED_SCOPES.get(str(trigger.get("kind")), set())
    granted = set((customer.get("consent", {}) or {}).get("scope", []) or [])
    return required.issubset(granted)
