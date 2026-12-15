"""Deterministic, context-grounded composer used while the provider is mock-only.

This is deliberately conservative: every specific number, date, offer, source and
name is copied from the supplied context. It is a useful Phase 5 seam and a safe
fallback for the HTTP workflow; it does not claim to replace a generative provider.
"""
from __future__ import annotations

from typing import Any

from app.knowledge.context_builder import build_context
from app.knowledge.structured_retriever import StructuredRetriever
from app.llm.base import LLMProvider, ProviderError
from app.llm.prompt_builder import build_prompt
from app.llm.response_parser import ResponseParseError, parse_composition
from app.validators.grounding import GroundingError, enforce_application_fields, validate_grounding


def _first_name(merchant: dict[str, Any]) -> str:
    identity = merchant.get("identity", {})
    return str(identity.get("owner_first_name") or identity.get("name", "there")).split()[0].strip(" ,.'")


def _merchant_name(merchant: dict[str, Any]) -> str:
    return str(merchant.get("identity", {}).get("name") or "the merchant")


def _active_offer(category: dict[str, Any], merchant: dict[str, Any]) -> str | None:
    for offer in merchant.get("offers", []):
        if offer.get("status") == "active" and offer.get("title"):
            return str(offer["title"])
    for offer in category.get("offer_catalog", []):
        if offer.get("title"):
            return str(offer["title"])
    return None


def _digest_item(category: dict[str, Any], trigger: dict[str, Any]) -> dict[str, Any] | None:
    item_id = trigger.get("payload", {}).get("top_item_id")
    for item in category.get("digest", []):
        if item_id and item.get("id") == item_id:
            return item
    return category.get("digest", [None])[0]


class ComposerService:
    """Compose one grounded message from the four-context contract."""

    def compose(self, category: dict[str, Any], merchant: dict[str, Any],
                trigger: dict[str, Any], customer: dict[str, Any] | None = None) -> dict[str, Any]:
        kind = str(trigger.get("kind", "context_update"))
        payload = trigger.get("payload", {}) or {}
        send_as = "merchant_on_behalf" if customer is not None or trigger.get("scope") == "customer" else "vera"
        suppression_key = str(trigger.get("suppression_key", f"{kind}:{merchant.get('merchant_id', '')}"))
        if customer is not None or trigger.get("scope") == "customer":
            body, cta, rationale, _params = self._customer_message(
                category, merchant, trigger, customer or {}, kind, payload
            )
        else:
            body, cta, rationale, _params = self._merchant_message(
                category, merchant, trigger, kind, payload
            )
        return {
            "body": body,
            "cta": cta,
            "send_as": send_as,
            "suppression_key": suppression_key,
            "rationale": rationale,
        }

    def compose_with_provider(self, category: dict[str, Any], merchant: dict[str, Any],
                              trigger: dict[str, Any], customer: dict[str, Any] | None,
                              provider: LLMProvider) -> dict[str, Any]:
        """Use Gemini when explicitly configured, falling back to deterministic output."""
        baseline = self.compose(category, merchant, trigger, customer)
        baseline.update({"template_name": f"vera_{trigger.get('kind', 'context_update')}_v1",
                         "template_params": []})
        if getattr(provider, "name", "mock") != "gemini":
            return baseline
        try:
            bundle = build_context(category, merchant, trigger, customer, strict=True)
            evidence = StructuredRetriever().retrieve(bundle)
            system_prompt, user_prompt = build_prompt(bundle.as_dict(), evidence)
            response = provider.generate_json(system_prompt, user_prompt)
            candidate = enforce_application_fields(parse_composition(response.text), bundle)
            validate_grounding(candidate, bundle)
            baseline.update({
                "body": candidate.body, "cta": candidate.cta,
                "send_as": candidate.send_as, "suppression_key": candidate.suppression_key,
                "rationale": candidate.rationale,
            })
            return baseline
        except (ProviderError, ResponseParseError, GroundingError, ValueError):
            return baseline

    def _merchant_message(self, category: dict[str, Any], merchant: dict[str, Any],
                          trigger: dict[str, Any], kind: str,
                          payload: dict[str, Any]) -> tuple[str, str, str, list[Any]]:
        name = _first_name(merchant)
        category_name = str(category.get("display_name") or category.get("slug") or "your category")
        if kind == "research_digest":
            item = _digest_item(category, trigger) or {}
            title = item.get("title", "a new research item")
            source = item.get("source")
            cohort = merchant.get("customer_aggregate", {}).get("high_risk_adult_count")
            anchor = f"your {cohort} high-risk-adult patients" if cohort else "your patient mix"
            citation = f" Source: {source}." if source else ""
            body = f"{name}, a new {category_name.lower()} research item is relevant to {anchor}: {title}.{citation} Worth a look? I can pull the source and draft a patient-ed note."
            return body, "open_ended", "research item matched to the merchant context and category digest", [name, title, source]
        if kind in {"regulation_change", "compliance_alert", "supply_alert"}:
            item = _digest_item(category, trigger) or {}
            source = item.get("source") or trigger.get("source")
            detail = payload.get("affected_batches")
            if detail:
                detail_text = f"affected batches {', '.join(map(str, detail))}"
            else:
                detail_text = str(item.get("title") or payload.get("molecule") or "a compliance update")
            body = f"{name}, please review this {category_name.lower()} alert: {detail_text}."
            if source:
                body += f" Source: {source}."
            body += " Want me to turn the verified details into a checklist?"
            return body, "open_ended", "compliance or supply alert is grounded in the trigger and source context", [name, detail_text, source]
        if kind in {"perf_dip", "seasonal_perf_dip"}:
            metric = str(payload.get("metric") or "performance")
            delta = payload.get("delta_pct")
            delta_text = f"{abs(float(delta)):.0%}" if isinstance(delta, (int, float)) else "a recent change"
            framing = "this is marked as an expected seasonal pattern" if payload.get("is_expected_seasonal") else "here is a focused way to investigate it"
            body = f"{name}, your {metric} moved by {delta_text} in the stated window; {framing}. Want me to draft the next practical step?"
            return body, "open_ended", "performance movement is quoted from the trigger and framed without inventing a cause", [name, metric, delta]
        if kind == "renewal_due":
            days = payload.get("days_remaining", merchant.get("subscription", {}).get("days_remaining"))
            plan = payload.get("plan", merchant.get("subscription", {}).get("plan", "current plan"))
            body = f"{name}, your {plan} plan has {days} days remaining. Want me to prepare the renewal details?"
            return body, "open_ended", "renewal timing and plan are taken from subscription context", [name, plan, days]
        if kind == "active_planning_intent":
            topic = str(payload.get("intent_topic", "your idea")).replace("_", " ")
            body = f"{name}, here is a starter outline for {topic}: audience, offer, timing and one channel to test. Want me to turn it into a draft you can edit?"
            return body, "open_ended", "continued the merchant's explicit planning intent without adding unsupported facts", [name, topic]
        if kind == "curious_ask_due":
            body = f"Hi {name}! What service has been most requested this week at {_merchant_name(merchant)}? I can turn your answer into a short post and customer reply."
            return body, "open_ended", "low-friction question matches the curious-ask trigger", [name, _merchant_name(merchant)]
        if kind == "ipl_match_today":
            match = payload.get("match", "the match")
            offer = _active_offer(category, merchant)
            offer_text = f" Your active offer is {offer}." if offer else ""
            body = f"Quick heads-up {name}: {match} is today at the supplied venue/time.{offer_text} Want me to draft a time-bound message using only that offer?"
            return body, "open_ended", "match timing and any offer are grounded in trigger and merchant context", [name, match, offer]
        detail = payload.get("metric_or_topic") or kind.replace("_", " ")
        body = f"{name}, I have a {detail} update for {_merchant_name(merchant)}. Want me to prepare the next step?"
        return body, "open_ended", "generic fallback uses only the trigger kind and merchant identity", [name, detail]

    def _customer_message(self, category: dict[str, Any], merchant: dict[str, Any],
                          trigger: dict[str, Any], customer: dict[str, Any], kind: str,
                          payload: dict[str, Any]) -> tuple[str, str, str, list[Any]]:
        customer_name = str(customer.get("identity", {}).get("name") or "there")
        merchant_name = _merchant_name(merchant)
        language = str(customer.get("identity", {}).get("language_pref", "")).lower()
        mix = "Apke liye " if "hi" in language else ""
        if kind == "recall_due":
            slots = payload.get("available_slots", [])
            slot_text = ", ".join(str(slot.get("label")) for slot in slots[:2] if slot.get("label"))
            offer = _active_offer(category, merchant)
            details = f" {mix}{slot_text}." if slot_text else ""
            if offer:
                details += f" {offer}."
            body = f"Hi {customer_name}, {merchant_name} here. Your {str(payload.get('service_due', 'scheduled service')).replace('_', ' ')} is due.{details} Reply with a preferred slot or tell us what works."
            return body, "open_ended", "recall reminder uses the customer's due service, consented relationship and supplied slots", [customer_name, slot_text, offer]
        if kind in {"appointment_tomorrow", "trial_followup"}:
            options = payload.get("available_slots") or payload.get("next_session_options") or []
            slot_text = ", ".join(str(item.get("label")) for item in options[:2] if item.get("label"))
            detail = f" {mix}{slot_text}." if slot_text else ""
            body = f"Hi {customer_name}, {merchant_name} here. Your follow-up is due soon.{detail} Would you like us to hold one of those supplied slots?"
            return body, "open_ended", "appointment follow-up uses only the supplied availability and customer context", [customer_name, slot_text]
        if kind == "customer_lapsed_hard":
            focus = payload.get("previous_focus") or customer.get("preferences", {}).get("training_focus")
            focus_text = f" for {focus.replace('_', ' ')}" if focus else ""
            body = f"Hi {customer_name}, {merchant_name} here. It has been {payload.get('days_since_last_visit', 'a while')} days since your last visit—no pressure or judgement. We can help you restart{focus_text}. Want us to hold a trial spot?"
            return body, "open_ended", "win-back is no-shame and grounded in the supplied lapse and preference context", [customer_name, payload.get("days_since_last_visit"), focus]
        if kind == "chronic_refill_due":
            medicines = ", ".join(map(str, payload.get("molecule_list", [])))
            due = payload.get("stock_runs_out_iso", "the supplied refill date")
            body = f"Namaste {customer_name}, {merchant_name} here. Your listed medicines ({medicines}) are due for refill around {due}. Reply CONFIRM if you want the pharmacy to review the refill details."
            return body, "open_ended", "refill message uses only supplied medicines, date and merchant attribution", [customer_name, medicines, due]
        if kind == "wedding_package_followup":
            wedding_date = payload.get("wedding_date") or customer.get("preferences", {}).get("wedding_date")
            body = f"Hi {customer_name}, {merchant_name} here. Your bridal follow-up window is open for the supplied wedding date {wedding_date}. Want us to share the next available program details?"
            return body, "open_ended", "bridal follow-up uses the customer's supplied wedding date and trigger window", [customer_name, wedding_date]
        body = f"Hi {customer_name}, {merchant_name} here. We have a relevant update from your recent activity. Would you like the details?"
        return body, "open_ended", "customer message uses merchant attribution and avoids unsupported claims", [customer_name, merchant_name]
