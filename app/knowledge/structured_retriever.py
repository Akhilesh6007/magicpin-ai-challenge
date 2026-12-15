"""Lightweight structured retrieval over the four supplied contexts."""
from __future__ import annotations

from typing import Any

from app.knowledge.context_builder import ContextBundle


class StructuredRetriever:
    """Retrieve only evidence addressed by IDs or directly present in context."""

    def retrieve(self, bundle: ContextBundle) -> dict[str, Any]:
        category = bundle.category
        merchant = bundle.merchant
        trigger = bundle.trigger
        customer = bundle.customer
        payload = trigger.get("payload") or {}
        raw_reference = payload.get("top_item_id") or payload.get("digest_item_id") or payload.get("top_item")
        research_id = raw_reference.get("id") if isinstance(raw_reference, dict) else raw_reference
        research_item = None
        if research_id:
            research_item = next(
                (item for item in category.get("digest", []) if item.get("id") == research_id), None
            )
        active_offers = [offer for offer in merchant.get("offers", [])
                         if offer.get("status") == "active"]
        category_offers = list(category.get("offer_catalog", []))
        performance = merchant.get("performance", {})
        peer_stats = category.get("peer_stats", {})
        return {
            "research_item": research_item,
            "research_citation": research_item.get("source") if research_item else None,
            "merchant_performance": performance,
            "category_benchmarks": peer_stats,
            "active_merchant_offers": active_offers,
            "category_offer_templates": category_offers,
            "seasonal_opportunities": category.get("seasonal_beats", []),
            "trend_signals": category.get("trend_signals", []),
            "customer_preferences": (customer or {}).get("preferences", {}),
            "customer_consent": (customer or {}).get("consent", {}),
            "conversation_history": merchant.get("conversation_history", []),
            "trigger_evidence": {
                "id": trigger.get("id"), "kind": trigger.get("kind"),
                "source": trigger.get("source"), "urgency": trigger.get("urgency"),
                "suppression_key": trigger.get("suppression_key"), "payload": payload,
            },
        }
