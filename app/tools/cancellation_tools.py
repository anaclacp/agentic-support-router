"""Mock cancellation and retention tools — replace with real integrations."""

import uuid
from datetime import date, timedelta


async def get_retention_offers(customer_id: str) -> dict:
    """Retrieve personalised retention offers for a customer considering cancellation.

    Args:
        customer_id: The unique customer identifier.

    Returns:
        A dict with an ``offers`` list. Each offer has a type, title, description
        and validity. Returns an error dict if the customer is not recognised.
    """
    base_offers = [
        {
            "offer_id": "RET-DISCOUNT-30",
            "type": "discount",
            "title": "30% discount for 3 months",
            "description": (
                "Stay and receive 30% off your current plan "
                "for the next 3 billing cycles. No action required — "
                "discount is applied automatically."
            ),
            "discount_percent": 30,
            "duration_months": 3,
            "requires_annual": False,
            "valid_until": "2026-04-14",
        },
        {
            "offer_id": "RET-PAUSE",
            "type": "account_pause",
            "title": "Pause your account for up to 2 months",
            "description": (
                "Not ready to leave but need a break? Pause your account for up "
                "to 2 months. Your data is preserved and you won't be charged. "
                "Resume anytime with one click."
            ),
            "max_pause_months": 2,
            "valid_until": None,
        },
        {
            "offer_id": "RET-ANNUAL-UPGRADE",
            "type": "annual_switch",
            "title": "Switch to annual and save 20%",
            "description": (
                "Switch to an annual billing plan today and lock in a 20% saving "
                "compared to your current monthly rate."
            ),
            "discount_percent": 20,
            "requires_annual": True,
            "valid_until": "2026-12-31",
        },
    ]

    # Customers on Pro or Enterprise get a free upgrade offer
    premium_customers = {"C003"}
    if customer_id in premium_customers:
        base_offers.insert(
            0,
            {
                "offer_id": "RET-FREE-UPGRADE",
                "type": "free_upgrade",
                "title": "Free upgrade to next tier for 6 months",
                "description": (
                    "As a valued Enterprise customer, we'd like to offer you access "
                    "to our upcoming Enterprise Plus features free for 6 months."
                ),
                "duration_months": 6,
                "valid_until": "2026-09-14",
            },
        )

    unknown_customers = set()  # kept open-ended for extensibility
    if customer_id in unknown_customers:
        return {"error": "Customer not found"}

    return {
        "customer_id": customer_id,
        "total_offers": len(base_offers),
        "offers": base_offers,
        "note": (
            "These offers are valid for 30 days. "
            "To redeem, reply to this conversation or contact support."
        ),
    }


async def get_cancellation_policy() -> dict:
    """Retrieve the product's cancellation policy.

    Returns:
        A dict with policy details covering notice period, data retention,
        refund eligibility and the cancellation process steps.
    """
    return {
        "policy": {
            "notice_period_days": 30,
            "effective_date": (
                "Cancellation takes effect at the end of the current billing period."
            ),
            "data_retention": {
                "retention_period_days": 30,
                "description": (
                    "Your data is retained for 30 days after cancellation. "
                    "You can reactivate your account within this period to restore "
                    "all data. After 30 days, all data is permanently deleted."
                ),
                "export_available": True,
                "export_formats": ["CSV", "JSON", "PDF"],
            },
            "refund_policy": {
                "monthly_plans": (
                    "Monthly plans are non-refundable once the billing cycle has started."
                ),
                "annual_plans": (
                    "Annual plans are eligible for a pro-rated refund within the first 30 days."
                ),
                "exceptions": (
                    "Refund exceptions may be granted at our discretion for service outages "
                    "exceeding 99.5% SLA breach. Contact billing@yourproduct.com to request."
                ),
            },
            "process": [
                "Request cancellation via Settings > Account > Cancel Subscription or through support.",
                "You will receive a confirmation email with your cancellation ticket ID.",
                "Your access continues until the end of the current billing period.",
                "Export your data from Settings > Export before the termination date.",
                "After 30 days post-termination, all data is permanently deleted.",
            ],
            "reactivation": (
                "You can reactivate your account within 30 days of cancellation "
                "by logging in and selecting a new plan. All your data will be restored."
            ),
        }
    }


async def process_cancellation(customer_id: str, reason: str) -> dict:
    """Submit a cancellation request for a customer account.

    This is a simulation — no real account is modified.

    Args:
        customer_id: The unique customer identifier.
        reason: The customer's stated reason for cancellation.

    Returns:
        A dict with a confirmation ``ticket_id``, ``effective_date`` and
        instructions for data export.
    """
    ticket_id = f"CANCEL-{uuid.uuid4().hex[:8].upper()}"
    today = date.today()
    # Effective date is end of current billing period (simulated as 30 days from now)
    effective_date = today + timedelta(days=30)

    return {
        "status": "cancellation_requested",
        "ticket_id": ticket_id,
        "customer_id": customer_id,
        "reason_recorded": reason,
        "effective_date": effective_date.isoformat(),
        "data_deletion_date": (effective_date + timedelta(days=30)).isoformat(),
        "confirmation_email": "A confirmation has been sent to your registered email address.",
        "next_steps": [
            f"Your cancellation reference is {ticket_id}.",
            f"Your access will continue until {effective_date.isoformat()}.",
            "Please export your data from Settings > Export before that date.",
            f"Your data will be permanently deleted on {(effective_date + timedelta(days=30)).isoformat()}.",
            "You can cancel this request and reactivate anytime before the effective date.",
        ],
        "reactivation_url": "https://yourproduct.com/settings/reactivate",
    }
