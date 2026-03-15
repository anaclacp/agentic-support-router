"""JSON tool schemas in OpenAI/Groq format for all 12 support tools."""

# ---------------------------------------------------------------------------
# Billing tools
# ---------------------------------------------------------------------------

GET_CUSTOMER_PLAN_SCHEMA = {
    "type": "function",
    "function": {
        "name": "get_customer_plan",
        "description": (
            "Retrieve the current subscription plan details for a customer, "
            "including plan name, price, billing cycle, next billing date and status."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "customer_id": {
                    "type": "string",
                    "description": "The unique customer identifier, e.g. 'C001'.",
                }
            },
            "required": ["customer_id"],
        },
    },
}

GET_INVOICE_SCHEMA = {
    "type": "function",
    "function": {
        "name": "get_invoice",
        "description": (
            "Retrieve details of a specific invoice by its ID, including "
            "the associated customer, amount, payment status and due date."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "invoice_id": {
                    "type": "string",
                    "description": "The invoice identifier, e.g. 'INV-2024-001'.",
                }
            },
            "required": ["invoice_id"],
        },
    },
}

GET_PAYMENT_METHODS_SCHEMA = {
    "type": "function",
    "function": {
        "name": "get_payment_methods",
        "description": (
            "Retrieve all payment methods registered for a customer, "
            "including card details, payment types and their status."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "customer_id": {
                    "type": "string",
                    "description": "The unique customer identifier, e.g. 'C001'.",
                }
            },
            "required": ["customer_id"],
        },
    },
}

# ---------------------------------------------------------------------------
# Technical tools
# ---------------------------------------------------------------------------

CHECK_SERVICE_STATUS_SCHEMA = {
    "type": "function",
    "function": {
        "name": "check_service_status",
        "description": (
            "Check the current operational status of a service component. "
            "Returns status (operational, degraded, outage), latency, and a brief message."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "service_name": {
                    "type": "string",
                    "description": (
                        "Name of the service to check. "
                        "One of: 'api', 'dashboard', 'notifications', 'integrations', 'mobile'."
                    ),
                }
            },
            "required": ["service_name"],
        },
    },
}

GET_KNOWN_ISSUES_SCHEMA = {
    "type": "function",
    "function": {
        "name": "get_known_issues",
        "description": (
            "Retrieve a list of currently known issues for a given category. "
            "Useful to check whether a reported problem is already tracked."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "category": {
                    "type": "string",
                    "description": (
                        "Issue category to filter by. "
                        "Examples: 'integrations', 'performance', 'mobile', 'auth', 'notifications'."
                    ),
                }
            },
            "required": ["category"],
        },
    },
}

GET_ERROR_DETAILS_SCHEMA = {
    "type": "function",
    "function": {
        "name": "get_error_details",
        "description": (
            "Look up the detailed description and recommended resolution steps for a "
            "specific error code reported by the customer."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "error_code": {
                    "type": "string",
                    "description": (
                        "The error code to look up, e.g. 'ERR_SYNC_001', "
                        "'ERR_AUTH_403', 'ERR_IMPORT_005'."
                    ),
                }
            },
            "required": ["error_code"],
        },
    },
}

# ---------------------------------------------------------------------------
# Sales tools
# ---------------------------------------------------------------------------

GET_AVAILABLE_PLANS_SCHEMA = {
    "type": "function",
    "function": {
        "name": "get_available_plans",
        "description": (
            "Retrieve all available subscription plans with their features, "
            "pricing, user limits and storage quotas."
        ),
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
}

GET_PROMOTIONS_SCHEMA = {
    "type": "function",
    "function": {
        "name": "get_promotions",
        "description": (
            "Retrieve currently active promotions and discounts. "
            "Optionally filter by plan type to get plan-specific offers."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "plan_type": {
                    "type": "string",
                    "description": (
                        "Optional plan type to filter promotions. "
                        "One of: 'starter', 'pro', 'enterprise'. Omit to get all promotions."
                    ),
                }
            },
            "required": [],
        },
    },
}

COMPARE_PLANS_SCHEMA = {
    "type": "function",
    "function": {
        "name": "compare_plans",
        "description": (
            "Generate a side-by-side comparison of two subscription plans, "
            "highlighting differences in features, pricing and limits."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "plan_a": {
                    "type": "string",
                    "description": "Name of the first plan to compare, e.g. 'starter'.",
                },
                "plan_b": {
                    "type": "string",
                    "description": "Name of the second plan to compare, e.g. 'pro'.",
                },
            },
            "required": ["plan_a", "plan_b"],
        },
    },
}

# ---------------------------------------------------------------------------
# Cancellation tools
# ---------------------------------------------------------------------------

GET_RETENTION_OFFERS_SCHEMA = {
    "type": "function",
    "function": {
        "name": "get_retention_offers",
        "description": (
            "Retrieve personalised retention offers for a customer who is considering "
            "cancellation. May include discounts, free upgrades or account pause options."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "customer_id": {
                    "type": "string",
                    "description": "The unique customer identifier, e.g. 'C001'.",
                }
            },
            "required": ["customer_id"],
        },
    },
}

GET_CANCELLATION_POLICY_SCHEMA = {
    "type": "function",
    "function": {
        "name": "get_cancellation_policy",
        "description": (
            "Retrieve the product's cancellation policy, including notice period, "
            "data retention rules and refund eligibility."
        ),
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
}

PROCESS_CANCELLATION_SCHEMA = {
    "type": "function",
    "function": {
        "name": "process_cancellation",
        "description": (
            "Submit a cancellation request for a customer account. "
            "Returns a confirmation ticket ID and the scheduled termination date."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "customer_id": {
                    "type": "string",
                    "description": "The unique customer identifier, e.g. 'C001'.",
                },
                "reason": {
                    "type": "string",
                    "description": (
                        "The customer's stated reason for cancellation, "
                        "e.g. 'too expensive', 'switching to competitor', 'no longer needed'."
                    ),
                },
            },
            "required": ["customer_id", "reason"],
        },
    },
}
