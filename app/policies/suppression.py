def recipient_key(merchant_id: str | None, customer_id: str | None) -> str:
    return f"customer:{customer_id}" if customer_id else f"merchant:{merchant_id}"
