"""Build and validate the four-context bundle used by retrieval and prompts."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


class ContextIntegrityError(ValueError):
    """Context identities do not describe the same merchant/customer relationship."""


@dataclass(frozen=True)
class ContextBundle:
    category: dict[str, Any]
    merchant: dict[str, Any]
    trigger: dict[str, Any]
    customer: dict[str, Any] | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "category": self.category,
            "merchant": self.merchant,
            "trigger": self.trigger,
            "customer": self.customer,
        }


def build_context(category: dict[str, Any], merchant: dict[str, Any],
                  trigger: dict[str, Any], customer: dict[str, Any] | None = None,
                  *, strict: bool = True) -> ContextBundle:
    category_slug = category.get("slug")
    merchant_category = merchant.get("category_slug")
    if strict and category_slug and merchant_category and category_slug != merchant_category:
        raise ContextIntegrityError("merchant category does not match category context")
    trigger_merchant = trigger.get("merchant_id")
    merchant_id = merchant.get("merchant_id")
    if strict and trigger_merchant and merchant_id and trigger_merchant != merchant_id:
        raise ContextIntegrityError("trigger merchant does not match merchant context")
    customer_id = customer.get("customer_id") if customer else None
    if strict and customer and customer.get("merchant_id") and merchant_id \
            and customer.get("merchant_id") != merchant_id:
        raise ContextIntegrityError("customer does not belong to merchant")
    if strict and trigger.get("scope") == "customer" and customer is None:
        raise ContextIntegrityError("customer trigger requires customer context")
    if strict and trigger.get("customer_id") and customer_id \
            and trigger.get("customer_id") != customer_id:
        raise ContextIntegrityError("trigger customer does not match customer context")
    return ContextBundle(category, merchant, trigger, customer)
