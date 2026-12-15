STRATEGIES = {
    "research_digest": "research_evidence",
    "perf_dip": "performance_investigation",
    "seasonal_perf_dip": "seasonal_reframe",
    "perf_spike": "performance_amplification",
    "active_planning_intent": "continue_planning",
    "curious_ask_due": "curiosity_question",
    "recall_due": "customer_reminder",
    "appointment_tomorrow": "appointment_reminder",
    "trial_followup": "appointment_followup",
    "customer_lapsed_hard": "no_shame_winback",
    "wedding_package_followup": "bridal_followup",
    "chronic_refill_due": "refill_reminder",
}


def strategy_for(kind: str) -> str:
    return STRATEGIES.get(kind, "safe_context_update")
