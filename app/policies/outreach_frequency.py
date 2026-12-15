def over_contacted(history: list[dict] | None, max_messages: int = 3) -> bool:
    return len(history or []) >= max_messages
