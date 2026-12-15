"""Allowlisted, side-effect-free internal drafting tools."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ToolResult:
    body: str
    cta: str = "open_ended"
    tool_name: str = ""


class InternalToolRegistry:
    def __init__(self):
        self._tools = {
            "draft_gbp_post": self._gbp,
            "draft_marketing_campaign": self._campaign,
            "prepare_offer_recommendation": self._offer,
            "analyze_merchant_performance": self._performance,
            "summarize_research": self._research,
            "prepare_patient_education": self._education,
            "prepare_onboarding_next_steps": self._onboarding,
            "draft_customer_reminder": self._reminder,
            "prepare_booking_next_steps": self._booking,
        }

    @property
    def allowed_tools(self):
        return tuple(self._tools)

    def run(self, name: str, context: dict) -> ToolResult:
        if name not in self._tools:
            raise ValueError(f"tool not allowlisted: {name}")
        return self._tools[name](context)

    def _generic(self, name, text):
        return ToolResult(text, tool_name=name)

    def _gbp(self, c):
        return self._generic(
            "draft_gbp_post",
            f"Draft post for {c.get('merchant_name', 'your business')}: highlight the supplied offer and invite customers to enquire.",
        )

    def _campaign(self, c):
        return self._generic(
            "draft_marketing_campaign",
            "Campaign draft: audience, offer, timing and one measurable channel using only the supplied context.",
        )

    def _offer(self, c):
        return self._generic(
            "prepare_offer_recommendation",
            "Offer recommendation prepared from the active offer and supplied performance signals.",
        )

    def _performance(self, c):
        return self._generic(
            "analyze_merchant_performance",
            "Performance summary: review the supplied metric movement and test one practical next step.",
        )

    def _research(self, c):
        return self._generic(
            "summarize_research",
            "Research summary prepared from the supplied category digest and citation.",
        )

    def _education(self, c):
        return self._generic(
            "prepare_patient_education",
            "Patient education note drafted from verified supplied information; it is not a diagnosis.",
        )

    def _onboarding(self, c):
        return self._generic(
            "prepare_onboarding_next_steps",
            "Next steps: confirm business details, review the profile, and choose a first offer or post.",
        )

    def _reminder(self, c):
        return self._generic(
            "draft_customer_reminder",
            "Reminder draft prepared from the supplied service and available slots.",
        )

    def _booking(self, c):
        return self._generic(
            "prepare_booking_next_steps",
            "Booking next steps: choose one of the supplied slots or share a preferred time.",
        )
