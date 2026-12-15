"""Practical grounding checks for structured model candidates.

These checks catch common unsupported claims; they do not prove factual correctness.
"""
from __future__ import annotations

import re
from typing import Any

from app.knowledge.context_builder import ContextBundle
from app.llm.response_parser import LLMComposition

ALLOWED_CTA = {"open_ended", "yes_no", "none"}


class GroundingError(ValueError):
    """Candidate violates an application-level grounding rule."""


def _walk_numbers(value: Any):
    if isinstance(value, dict):
        for item in value.values():
            yield from _walk_numbers(item)
    elif isinstance(value, list):
        for item in value:
            yield from _walk_numbers(item)
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        yield float(value)


def _allowed_amounts(bundle: ContextBundle) -> set[str]:
    offers = bundle.merchant.get("offers", [])
    if bundle.customer is None:
        offers = offers + bundle.category.get("offer_catalog", [])
    amounts: set[str] = set()
    for offer in offers:
        value = offer.get("value")
        if value is not None:
            amounts.add(str(value).replace(",", ""))
        for match in re.findall(r"(?:₹|Rs\.?\s*)([\d,]+)", str(offer.get("title", "")), re.I):
            amounts.add(match.replace(",", ""))
    return amounts


def validate_grounding(candidate: LLMComposition, bundle: ContextBundle) -> None:
    body = candidate.body.strip()
    if len(body) > 900:
        raise GroundingError("body exceeds WhatsApp composition budget")
    expected_sender = "merchant_on_behalf" if bundle.customer is not None or bundle.trigger.get("scope") == "customer" else "vera"
    if candidate.send_as != expected_sender:
        raise GroundingError("sender attribution does not match recipient context")
    expected_key = str(bundle.trigger.get("suppression_key", ""))
    if expected_key and candidate.suppression_key != expected_key:
        raise GroundingError("suppression key is not derived from trigger context")
    if candidate.cta not in ALLOWED_CTA:
        raise GroundingError("unsupported CTA")
    taboos = bundle.category.get("voice", {}).get("vocab_taboo", [])
    lowered = body.casefold()
    for taboo in taboos:
        if str(taboo).casefold() in lowered:
            raise GroundingError("category-prohibited wording detected")
    for amount in re.findall(r"(?:₹|Rs\.?\s*)([\d,]+)", body, re.I):
        if amount.replace(",", "") not in _allowed_amounts(bundle):
            raise GroundingError("currency amount is not grounded in offer evidence")
    evidence_numbers = set(_walk_numbers(bundle.as_dict()))
    for percent in re.findall(r"(\d+(?:\.\d+)?)\s*%", body):
        value = float(percent)
        if value not in evidence_numbers and value / 100 not in evidence_numbers:
            raise GroundingError("percentage claim is not grounded in context evidence")
    if bundle.trigger.get("kind") in {"research_digest", "regulation_change", "supply_alert"}:
        source = next((item.get("source") for item in bundle.category.get("digest", [])
                       if item.get("id") == (bundle.trigger.get("payload") or {}).get("top_item_id")), None)
        if source and source.casefold() in lowered and source not in candidate.body:
            raise GroundingError("research source citation mismatch")


def enforce_application_fields(candidate: LLMComposition, bundle: ContextBundle) -> LLMComposition:
    sender = "merchant_on_behalf" if bundle.customer is not None or bundle.trigger.get("scope") == "customer" else "vera"
    key = str(bundle.trigger.get("suppression_key") or candidate.suppression_key)
    return candidate.model_copy(update={"send_as": sender, "suppression_key": key})
