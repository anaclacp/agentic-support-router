"""Tool registry — maps tool names to callables and their JSON schemas."""

import json
from collections.abc import Callable
from typing import Any

from app.core.exceptions import ToolExecutionError
from app.tools.billing_tools import (
    get_customer_plan,
    get_invoice,
    get_payment_methods,
)
from app.tools.cancellation_tools import (
    get_cancellation_policy,
    get_retention_offers,
    process_cancellation,
)
from app.tools.sales_tools import (
    compare_plans,
    get_available_plans,
    get_promotions,
)
from app.tools.schemas import (
    CHECK_SERVICE_STATUS_SCHEMA,
    COMPARE_PLANS_SCHEMA,
    GET_AVAILABLE_PLANS_SCHEMA,
    GET_CANCELLATION_POLICY_SCHEMA,
    GET_CUSTOMER_PLAN_SCHEMA,
    GET_ERROR_DETAILS_SCHEMA,
    GET_INVOICE_SCHEMA,
    GET_KNOWN_ISSUES_SCHEMA,
    GET_PAYMENT_METHODS_SCHEMA,
    GET_PROMOTIONS_SCHEMA,
    GET_RETENTION_OFFERS_SCHEMA,
    PROCESS_CANCELLATION_SCHEMA,
)
from app.tools.technical_tools import (
    check_service_status,
    get_error_details,
    get_known_issues,
)


class ToolRegistry:
    """Registry that maps tool names to async callables and their JSON schemas.

    Usage::

        registry = ToolRegistry()
        registry.register("my_tool", my_func, MY_SCHEMA)
        result = await registry.execute("my_tool", {"arg": "value"})
        schemas = registry.get_schemas(["my_tool"])
    """

    def __init__(self) -> None:
        """Initialise an empty registry."""
        self._tools: dict[str, Callable] = {}
        self._schemas: dict[str, dict] = {}

    def register(self, name: str, func: Callable, schema: dict) -> None:
        """Register a tool with its callable and JSON schema.

        Args:
            name: Unique tool name used for lookup and dispatch.
            func: Async callable that implements the tool.
            schema: Tool schema in OpenAI/Groq function-calling format.
        """
        self._tools[name] = func
        self._schemas[name] = schema

    async def execute(self, name: str, arguments: dict[str, Any]) -> str:
        """Execute a registered tool by name and return the result as a JSON string.

        Args:
            name: The registered tool name.
            arguments: Keyword arguments to pass to the tool callable.

        Returns:
            JSON-serialised string of the tool's return value.

        Raises:
            ToolExecutionError: If the tool is not registered or raises an exception.
        """
        if name not in self._tools:
            raise ToolExecutionError(
                f"Tool '{name}' is not registered.",
                tool_name=name,
            )
        try:
            result = await self._tools[name](**arguments)
            return json.dumps(result, ensure_ascii=False, default=str)
        except ToolExecutionError:
            raise
        except Exception as exc:
            raise ToolExecutionError(
                f"Tool '{name}' raised an unexpected error: {exc}",
                tool_name=name,
                details=str(exc),
            ) from exc

    def get_schemas(self, tool_names: list[str]) -> list[dict]:
        """Return the JSON schemas for a subset of registered tools.

        Args:
            tool_names: List of tool names whose schemas should be returned.

        Returns:
            List of schema dicts in OpenAI/Groq format, in the same order as
            *tool_names*. Unknown names are silently skipped.
        """
        return [self._schemas[n] for n in tool_names if n in self._schemas]


# ---------------------------------------------------------------------------
# Global registry instance — import this in agents and tests
# ---------------------------------------------------------------------------

registry = ToolRegistry()

# Billing
registry.register("get_customer_plan", get_customer_plan, GET_CUSTOMER_PLAN_SCHEMA)
registry.register("get_invoice", get_invoice, GET_INVOICE_SCHEMA)
registry.register("get_payment_methods", get_payment_methods, GET_PAYMENT_METHODS_SCHEMA)

# Technical
registry.register("check_service_status", check_service_status, CHECK_SERVICE_STATUS_SCHEMA)
registry.register("get_known_issues", get_known_issues, GET_KNOWN_ISSUES_SCHEMA)
registry.register("get_error_details", get_error_details, GET_ERROR_DETAILS_SCHEMA)

# Sales
registry.register("get_available_plans", get_available_plans, GET_AVAILABLE_PLANS_SCHEMA)
registry.register("get_promotions", get_promotions, GET_PROMOTIONS_SCHEMA)
registry.register("compare_plans", compare_plans, COMPARE_PLANS_SCHEMA)

# Cancellation
registry.register("get_retention_offers", get_retention_offers, GET_RETENTION_OFFERS_SCHEMA)
registry.register("get_cancellation_policy", get_cancellation_policy, GET_CANCELLATION_POLICY_SCHEMA)
registry.register("process_cancellation", process_cancellation, PROCESS_CANCELLATION_SCHEMA)
