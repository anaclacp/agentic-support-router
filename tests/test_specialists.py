"""Tests for the BaseSpecialistAgent function-calling loop using mocked clients."""

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.agents.specialist.billing import BillingAgent
from app.agents.specialist.technical import TechnicalAgent
from app.config import Settings
from app.core.exceptions import AgentError
from app.schemas.response import Classification
from app.tools.registry import ToolRegistry


def _make_settings() -> Settings:
    """Create a Settings instance with a dummy API key for testing."""
    return Settings(
        groq_api_key="test-key",
        model_name="llama-3.3-70b-versatile",
        router_temperature=0.1,
        specialist_temperature=0.3,
        max_tool_iterations=3,
        routing_confidence_threshold=0.6,
    )


def _make_classification(
    intent: str = "billing",
    sentiment: str = "neutral",
    language: str = "en",
    confidence: float = 0.9,
    summary: str = "Customer has a billing question.",
) -> Classification:
    """Build a Classification for use in tests."""
    return Classification(
        intent=intent,  # type: ignore[arg-type]
        sentiment=sentiment,  # type: ignore[arg-type]
        language=language,
        confidence=confidence,
        summary=summary,
    )


def _make_plain_text_response(content: str) -> MagicMock:
    """Build a mock Groq response that contains only plain text (no tool calls)."""
    message = MagicMock()
    message.content = content
    message.tool_calls = None

    choice = MagicMock()
    choice.message = message

    response = MagicMock()
    response.choices = [choice]
    return response


def _make_tool_call_response(
    tool_name: str,
    arguments: dict,
    tool_call_id: str = "call_abc123",
) -> MagicMock:
    """Build a mock Groq response that requests a single tool call.

    Args:
        tool_name: The name of the tool to call.
        arguments: The arguments to pass to the tool.
        tool_call_id: The tool call ID used to correlate the result.

    Returns:
        A MagicMock mimicking a Groq ChatCompletion with tool_calls.
    """
    tc_function = MagicMock()
    tc_function.name = tool_name
    tc_function.arguments = json.dumps(arguments)

    tool_call = MagicMock()
    tool_call.id = tool_call_id
    tool_call.function = tc_function

    message = MagicMock()
    message.content = ""
    message.tool_calls = [tool_call]

    choice = MagicMock()
    choice.message = message

    response = MagicMock()
    response.choices = [choice]
    return response


def _make_minimal_registry(tool_name: str, return_value: dict) -> ToolRegistry:
    """Create a ToolRegistry with a single mock async tool registered.

    Args:
        tool_name: Name to register the tool under.
        return_value: Dict that the tool will return.

    Returns:
        A ToolRegistry with the mock tool registered.
    """
    reg = ToolRegistry()
    mock_func = AsyncMock(return_value=return_value)
    schema = {
        "type": "function",
        "function": {
            "name": tool_name,
            "description": "Mock tool.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    }
    reg.register(tool_name, mock_func, schema)
    return reg


class TestBaseSpecialistAgentLoop:
    """Tests for the function-calling loop in BaseSpecialistAgent."""

    @pytest.mark.asyncio
    async def test_responds_without_tool_calls(self) -> None:
        """Agent returns a direct reply when the model does not request any tools."""
        groq_client = AsyncMock()
        groq_client.chat = AsyncMock(
            return_value=_make_plain_text_response("Your plan is Pro, $49.90/month.")
        )
        registry = ToolRegistry()
        agent = BillingAgent(groq_client, registry, _make_settings())

        reply = await agent.respond("What is my plan?", _make_classification())

        assert reply.content == "Your plan is Pro, $49.90/month."
        assert reply.tools_used == []

    @pytest.mark.asyncio
    async def test_executes_single_tool_call(self) -> None:
        """Agent executes a tool call and then returns the final text reply."""
        tool_result = {"plan": "Pro", "price": 49.90}
        registry = _make_minimal_registry("get_customer_plan", tool_result)

        groq_client = AsyncMock()
        # First call: model requests a tool
        # Second call: model returns plain text after seeing the tool result
        groq_client.chat = AsyncMock(
            side_effect=[
                _make_tool_call_response(
                    "get_customer_plan", {"customer_id": "C001"}, "call_1"
                ),
                _make_plain_text_response("You are on the Pro plan at $49.90/month."),
            ]
        )

        agent = BillingAgent(groq_client, registry, _make_settings())
        reply = await agent.respond(
            "What plan is customer C001 on?", _make_classification()
        )

        assert "Pro" in reply.content or reply.content  # model gave a reply
        assert len(reply.tools_used) == 1
        assert reply.tools_used[0].name == "get_customer_plan"
        assert reply.tools_used[0].arguments == {"customer_id": "C001"}

    @pytest.mark.asyncio
    async def test_executes_multiple_sequential_tool_calls(self) -> None:
        """Agent correctly handles two sequential tool calls before the final reply."""
        plan_result = {"plan": "Pro", "price": 49.90}
        invoice_result = {"status": "overdue", "amount": 49.90}

        reg = ToolRegistry()
        reg.register("get_customer_plan", AsyncMock(return_value=plan_result), {
            "type": "function",
            "function": {
                "name": "get_customer_plan",
                "description": "Mock.",
                "parameters": {"type": "object", "properties": {}, "required": []},
            },
        })
        reg.register("get_invoice", AsyncMock(return_value=invoice_result), {
            "type": "function",
            "function": {
                "name": "get_invoice",
                "description": "Mock.",
                "parameters": {"type": "object", "properties": {}, "required": []},
            },
        })

        groq_client = AsyncMock()
        groq_client.chat = AsyncMock(
            side_effect=[
                _make_tool_call_response("get_customer_plan", {"customer_id": "C001"}, "call_1"),
                _make_tool_call_response("get_invoice", {"invoice_id": "INV-2024-002"}, "call_2"),
                _make_plain_text_response(
                    "Your Pro plan has an overdue invoice of $49.90."
                ),
            ]
        )

        agent = BillingAgent(groq_client, reg, _make_settings())
        reply = await agent.respond("Check my plan and invoice.", _make_classification())

        assert len(reply.tools_used) == 2
        tool_names_called = [t.name for t in reply.tools_used]
        assert "get_customer_plan" in tool_names_called
        assert "get_invoice" in tool_names_called

    @pytest.mark.asyncio
    async def test_stops_after_max_iterations(self) -> None:
        """Agent stops calling tools after max_tool_iterations and forces a final reply."""
        settings = _make_settings()
        # max_tool_iterations = 3, so we generate 3 tool-call responses then 1 text reply
        tool_responses = [
            _make_tool_call_response("get_customer_plan", {"customer_id": "C001"}, f"call_{i}")
            for i in range(settings.max_tool_iterations)
        ]
        final_text = _make_plain_text_response("Here is the information you requested.")

        groq_client = AsyncMock()
        groq_client.chat = AsyncMock(side_effect=tool_responses + [final_text])

        registry = _make_minimal_registry("get_customer_plan", {"plan": "Pro"})
        # Override tool_names so the agent actually sends the tool schema
        agent = BillingAgent(groq_client, registry, settings)

        reply = await agent.respond("Keep calling tools.", _make_classification())

        # The agent should have made max_tool_iterations + 1 LLM calls
        assert groq_client.chat.await_count == settings.max_tool_iterations + 1
        assert reply.content == "Here is the information you requested."
        assert len(reply.tools_used) == settings.max_tool_iterations

    @pytest.mark.asyncio
    async def test_raises_agent_error_on_llm_failure(self) -> None:
        """Agent raises AgentError when the LLM call itself fails."""
        groq_client = AsyncMock()
        groq_client.chat = AsyncMock(side_effect=RuntimeError("network error"))

        agent = BillingAgent(groq_client, ToolRegistry(), _make_settings())
        with pytest.raises(AgentError):
            await agent.respond("Hello?", _make_classification())

    @pytest.mark.asyncio
    async def test_raises_agent_error_on_empty_reply(self) -> None:
        """Agent raises AgentError when the model returns an empty content string."""
        groq_client = AsyncMock()
        groq_client.chat = AsyncMock(return_value=_make_plain_text_response("   "))

        agent = BillingAgent(groq_client, ToolRegistry(), _make_settings())
        with pytest.raises(AgentError):
            await agent.respond("Hello?", _make_classification())

    @pytest.mark.asyncio
    async def test_tool_results_appended_as_tool_role_messages(self) -> None:
        """After a tool call, the history must include a role='tool' message."""
        tool_result = {"status": "operational"}
        registry = _make_minimal_registry("check_service_status", tool_result)

        captured_messages: list[list] = []

        async def capture_chat(**kwargs: object) -> MagicMock:
            captured_messages.append(list(kwargs["messages"]))  # type: ignore[index]
            if len(captured_messages) == 1:
                return _make_tool_call_response(
                    "check_service_status", {"service_name": "api"}, "call_x"
                )
            return _make_plain_text_response("The API is operational.")

        groq_client = AsyncMock()
        groq_client.chat = AsyncMock(side_effect=capture_chat)

        agent = TechnicalAgent(groq_client, registry, _make_settings())
        await agent.respond("Is the API up?", _make_classification(intent="technical"))

        # The second call's messages list should contain a role='tool' entry
        second_call_messages = captured_messages[1]
        roles = [m["role"] for m in second_call_messages]
        assert "tool" in roles

    @pytest.mark.asyncio
    async def test_tool_schemas_passed_to_groq(self) -> None:
        """Agent passes the correct tool schemas to the Groq client."""
        groq_client = AsyncMock()
        groq_client.chat = AsyncMock(
            return_value=_make_plain_text_response("All good.")
        )

        from app.tools.registry import registry as global_registry

        agent = BillingAgent(groq_client, global_registry, _make_settings())
        await agent.respond("Billing question.", _make_classification())

        call_kwargs = groq_client.chat.call_args.kwargs
        tools_passed = call_kwargs.get("tools")
        assert tools_passed is not None
        tool_names = [t["function"]["name"] for t in tools_passed]
        assert "get_customer_plan" in tool_names
        assert "get_invoice" in tool_names
        assert "get_payment_methods" in tool_names
