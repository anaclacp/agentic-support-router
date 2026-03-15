"""Mock billing tools — replace with real integrations (Stripe, Paddle, etc.)."""


async def get_customer_plan(customer_id: str) -> dict:
    """Retrieve the current subscription plan for a customer.

    Args:
        customer_id: The unique customer identifier.

    Returns:
        A dict with plan details, or ``{"error": "Customer not found"}`` if the
        customer ID is not recognised.
    """
    plans_db = {
        "C001": {
            "plan": "Pro",
            "price": 49.90,
            "billing_cycle": "monthly",
            "next_billing": "2026-04-01",
            "status": "active",
        },
        "C002": {
            "plan": "Starter",
            "price": 19.90,
            "billing_cycle": "monthly",
            "next_billing": "2026-04-15",
            "status": "active",
        },
        "C003": {
            "plan": "Enterprise",
            "price": 199.90,
            "billing_cycle": "yearly",
            "next_billing": "2027-01-01",
            "status": "active",
        },
    }
    return plans_db.get(customer_id, {"error": "Customer not found"})


async def get_invoice(invoice_id: str) -> dict:
    """Retrieve details of a specific invoice.

    Args:
        invoice_id: The invoice identifier, e.g. ``'INV-2024-001'``.

    Returns:
        A dict with invoice details, or ``{"error": "Invoice not found"}`` if
        the invoice ID is not recognised.
    """
    invoices_db = {
        "INV-2024-001": {
            "customer_id": "C001",
            "amount": 49.90,
            "status": "paid",
            "due_date": "2026-03-01",
        },
        "INV-2024-002": {
            "customer_id": "C001",
            "amount": 49.90,
            "status": "overdue",
            "due_date": "2026-02-01",
        },
        "INV-2024-003": {
            "customer_id": "C002",
            "amount": 19.90,
            "status": "pending",
            "due_date": "2026-03-15",
        },
    }
    return invoices_db.get(invoice_id, {"error": "Invoice not found"})


async def get_payment_methods(customer_id: str) -> dict:
    """Retrieve all payment methods registered for a customer.

    Args:
        customer_id: The unique customer identifier.

    Returns:
        A dict with a ``methods`` list, or ``{"error": "Customer not found"}`` if
        the customer ID is not recognised.
    """
    methods_db = {
        "C001": {
            "methods": [
                {
                    "type": "credit_card",
                    "last4": "4242",
                    "brand": "Visa",
                    "status": "active",
                },
                {"type": "pix", "status": "active"},
            ]
        },
        "C002": {
            "methods": [
                {
                    "type": "credit_card",
                    "last4": "1234",
                    "brand": "Mastercard",
                    "status": "expired",
                }
            ]
        },
        "C003": {
            "methods": [
                {
                    "type": "credit_card",
                    "last4": "9999",
                    "brand": "Amex",
                    "status": "active",
                },
                {"type": "boleto", "status": "active"},
            ]
        },
    }
    return methods_db.get(customer_id, {"error": "Customer not found"})
