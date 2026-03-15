"""Mock sales tools — replace with real plan/pricing integrations."""


async def get_available_plans() -> dict:
    """Retrieve all available subscription plans.

    Returns:
        A dict with a ``plans`` list. Each plan includes name, price, billing
        options, user limits, storage quota and feature list.
    """
    return {
        "plans": [
            {
                "name": "Starter",
                "slug": "starter",
                "monthly_price": 19.90,
                "yearly_price": 190.90,
                "yearly_savings": "20%",
                "max_users": 5,
                "storage_gb": 5,
                "features": [
                    "Up to 5 projects",
                    "Basic task management",
                    "Email support",
                    "Mobile app access",
                    "1 integration",
                    "Basic reporting",
                ],
                "highlight": "Great for individuals and small teams just getting started.",
            },
            {
                "name": "Pro",
                "slug": "pro",
                "monthly_price": 49.90,
                "yearly_price": 479.04,
                "yearly_savings": "20%",
                "max_users": 25,
                "storage_gb": 50,
                "features": [
                    "Unlimited projects",
                    "Advanced task management",
                    "Priority email & chat support",
                    "Mobile app access",
                    "10 integrations (Slack, GitHub, Jira, and more)",
                    "Advanced reporting & dashboards",
                    "Time tracking",
                    "Custom fields",
                    "Automations (up to 100/month)",
                ],
                "highlight": "Best for growing teams that need power and flexibility.",
            },
            {
                "name": "Enterprise",
                "slug": "enterprise",
                "monthly_price": 199.90,
                "yearly_price": 1918.90,
                "yearly_savings": "20%",
                "max_users": None,
                "storage_gb": 500,
                "features": [
                    "Unlimited projects",
                    "Unlimited users",
                    "24/7 dedicated support with SLA",
                    "Mobile app access",
                    "Unlimited integrations",
                    "Custom reporting & BI export",
                    "Time tracking & resource planning",
                    "Custom fields & workflows",
                    "Unlimited automations",
                    "SSO (SAML 2.0)",
                    "Advanced permissions & audit logs",
                    "Custom onboarding & training",
                    "Dedicated account manager",
                ],
                "highlight": "For large organisations that need security, compliance and scale.",
            },
        ]
    }


async def get_promotions(plan_type: str | None = None) -> dict:
    """Retrieve currently active promotions and discounts.

    Args:
        plan_type: Optional plan type to filter by.
            One of: ``'starter'``, ``'pro'``, ``'enterprise'``.
            Pass ``None`` to return all active promotions.

    Returns:
        A dict with a ``promotions`` list. Each promotion includes a title,
        description, discount, applicable plans and expiry date.
    """
    all_promotions = [
        {
            "id": "PROMO-ANNUAL-20",
            "title": "Annual Plan — Save 20%",
            "description": (
                "Switch to an annual billing cycle and save 20% compared to "
                "paying monthly. Discount applied immediately on upgrade."
            ),
            "discount": "20%",
            "type": "annual_billing",
            "applicable_plans": ["starter", "pro", "enterprise"],
            "expires_at": "2026-12-31",
            "code": None,
        },
        {
            "id": "PROMO-PRO-TRIAL",
            "title": "Pro Plan — 30-Day Free Trial",
            "description": (
                "New customers can try the Pro plan free for 30 days. "
                "No credit card required. Cancel anytime."
            ),
            "discount": "100% for 30 days",
            "type": "free_trial",
            "applicable_plans": ["pro"],
            "expires_at": "2026-06-30",
            "code": "PROTRIAL30",
        },
        {
            "id": "PROMO-STARTUP-50",
            "title": "Startup Discount — 50% off for 3 months",
            "description": (
                "Verified startups (less than 2 years old, under 10 employees) "
                "qualify for 50% off any plan for the first 3 months."
            ),
            "discount": "50% for 3 months",
            "type": "startup_discount",
            "applicable_plans": ["starter", "pro"],
            "expires_at": "2026-09-30",
            "code": "STARTUP50",
        },
        {
            "id": "PROMO-ENT-CUSTOM",
            "title": "Enterprise Custom Pricing",
            "description": (
                "Organisations with 100+ users qualify for custom pricing. "
                "Contact sales to receive a tailored quote."
            ),
            "discount": "negotiable",
            "type": "custom_pricing",
            "applicable_plans": ["enterprise"],
            "expires_at": None,
            "code": None,
        },
    ]

    if plan_type:
        normalised = plan_type.lower().strip()
        filtered = [
            p for p in all_promotions if normalised in p["applicable_plans"]
        ]
        return {"plan_type": plan_type, "promotions": filtered}

    return {"promotions": all_promotions}


async def compare_plans(plan_a: str, plan_b: str) -> dict:
    """Generate a side-by-side comparison of two subscription plans.

    Args:
        plan_a: Name of the first plan, e.g. ``'starter'``.
        plan_b: Name of the second plan, e.g. ``'pro'``.

    Returns:
        A dict with a ``comparison`` section containing differences between the
        two plans across pricing, limits and features.
        Returns an error dict if either plan name is not recognised.
    """
    plans_data = {
        "starter": {
            "name": "Starter",
            "monthly_price": 19.90,
            "yearly_price": 190.90,
            "max_users": 5,
            "max_projects": 5,
            "storage_gb": 5,
            "integrations": 1,
            "automations_per_month": 0,
            "custom_fields": False,
            "time_tracking": False,
            "advanced_reporting": False,
            "sso": False,
            "audit_logs": False,
            "support": "Email support",
            "sla": False,
        },
        "pro": {
            "name": "Pro",
            "monthly_price": 49.90,
            "yearly_price": 479.04,
            "max_users": 25,
            "max_projects": "unlimited",
            "storage_gb": 50,
            "integrations": 10,
            "automations_per_month": 100,
            "custom_fields": True,
            "time_tracking": True,
            "advanced_reporting": True,
            "sso": False,
            "audit_logs": False,
            "support": "Priority email & chat",
            "sla": False,
        },
        "enterprise": {
            "name": "Enterprise",
            "monthly_price": 199.90,
            "yearly_price": 1918.90,
            "max_users": "unlimited",
            "max_projects": "unlimited",
            "storage_gb": 500,
            "integrations": "unlimited",
            "automations_per_month": "unlimited",
            "custom_fields": True,
            "time_tracking": True,
            "advanced_reporting": True,
            "sso": True,
            "audit_logs": True,
            "support": "24/7 dedicated with SLA",
            "sla": True,
        },
    }

    a_key = plan_a.lower().strip()
    b_key = plan_b.lower().strip()

    if a_key not in plans_data:
        return {"error": f"Unknown plan '{plan_a}'. Valid plans: starter, pro, enterprise."}
    if b_key not in plans_data:
        return {"error": f"Unknown plan '{plan_b}'. Valid plans: starter, pro, enterprise."}

    plan_a_data = plans_data[a_key]
    plan_b_data = plans_data[b_key]

    comparison_rows = []
    fields = [
        ("Monthly Price", "monthly_price", "R$"),
        ("Yearly Price", "yearly_price", "R$"),
        ("Max Users", "max_users", ""),
        ("Max Projects", "max_projects", ""),
        ("Storage", "storage_gb", "GB"),
        ("Integrations", "integrations", ""),
        ("Automations/month", "automations_per_month", ""),
        ("Custom Fields", "custom_fields", ""),
        ("Time Tracking", "time_tracking", ""),
        ("Advanced Reporting", "advanced_reporting", ""),
        ("SSO (SAML)", "sso", ""),
        ("Audit Logs", "audit_logs", ""),
        ("Support", "support", ""),
        ("SLA", "sla", ""),
    ]
    for label, key, unit in fields:
        a_val = plan_a_data[key]
        b_val = plan_b_data[key]
        comparison_rows.append(
            {
                "feature": label,
                plan_a_data["name"]: f"{a_val}{(' ' + unit) if unit and not isinstance(a_val, bool) else ''}".strip(),
                plan_b_data["name"]: f"{b_val}{(' ' + unit) if unit and not isinstance(b_val, bool) else ''}".strip(),
            }
        )

    return {
        "plans_compared": [plan_a_data["name"], plan_b_data["name"]],
        "comparison": comparison_rows,
        "recommendation": (
            f"Upgrading from {plan_a_data['name']} to {plan_b_data['name']} gives you "
            f"more users, storage and integrations. "
            f"Annual billing saves 20% on either plan."
        ),
    }
