def sender_for(trigger: dict, customer: dict | None) -> str:
    return "merchant_on_behalf" if customer or trigger.get("scope") == "customer" else "vera"
