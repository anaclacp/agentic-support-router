"""Tests for the RouterAgent using a mocked GroqLLMClient."""

import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.agents.router_agent import RouterAgent
from app.config import Settings
from app.core.exceptions import RoutingError
from app.schemas.response import Classification


def _make_settings() -> Settings:
    """Create a Settings instance with a dummy API key for testing.

    Returns:
        Settings with test-safe values.
    """
    return Settings(
        groq_api_key="test-key",
        model_name="llama-3.3-70b-versatile",
        router_temperature=0.1,
        specialist_temperature=0.3,
        max_tool_iterations=3,
        routing_confidence_threshold=0.6,
    )


def _make_groq_response(content: str) -> MagicMock:
    """Build a mock Groq chat completion response with the given content string.

    Args:
        content: The string that the mocked model would return.

    Returns:
        A MagicMock that mimics the structure of a Groq ChatCompletion.
    """
    message = MagicMock()
    message.content = content
    message.tool_calls = None

    choice = MagicMock()
    choice.message = message

    response = MagicMock()
    response.choices = [choice]
    return response


class TestRouterAgentClassify:
    """Tests for RouterAgent.classify()."""

    @pytest.mark.asyncio
    async def test_valid_billing_classification(self) -> None:
        """RouterAgent.classify() parses a valid billing classification correctly."""
        payload = {
            "intent": "billing",
            "sentiment": "neutral",
            "language": "en",
            "confidence": 0.95,
            "summary": "Customer is asking about their invoice.",
        }
        groq_client = AsyncMock()
        groq_client.chat = AsyncMock(return_value=_make_groq_response(json.dumps(payload)))

        agent = RouterAgent(groq_client, _make_settings())
        result = await agent.classify("I have a question about my invoice.")

        assert isinstance(result, Classification)
        assert result.intent == "billing"
        assert result.sentiment == "neutral"
        assert result.language == "en"
        assert result.confidence == 0.95
        assert "invoice" in result.summary.lower()

    @pytest.mark.asyncio
    async def test_valid_technical_classification(self) -> None:
        """RouterAgent.classify() parses a technical intent."""
        payload = {
            "intent": "technical",
            "sentiment": "frustrated",
            "language": "pt-BR",
            "confidence": 0.88,
            "summary": "Customer is reporting a sync error.",
        }
        groq_client = AsyncMock()
        groq_client.chat = AsyncMock(return_value=_make_groq_response(json.dumps(payload)))

        agent = RouterAgent(groq_client, _make_settings())
        result = await agent.classify("Estou recebendo um erro ERR_SYNC_001.")

        assert result.intent == "technical"
        assert result.sentiment == "frustrated"
        assert result.language == "pt-BR"

    @pytest.mark.asyncio
    async def test_valid_cancellation_classification(self) -> None:
        """RouterAgent.classify() parses a cancellation intent."""
        payload = {
            "intent": "cancellation",
            "sentiment": "negative",
            "language": "en",
            "confidence": 0.91,
            "summary": "Customer wants to cancel their account.",
        }
        groq_client = AsyncMock()
        groq_client.chat = AsyncMock(return_value=_make_groq_response(json.dumps(payload)))

        agent = RouterAgent(groq_client, _make_settings())
        result = await agent.classify("I want to cancel my subscription.")

        assert result.intent == "cancellation"
        assert result.confidence == 0.91

    @pytest.mark.asyncio
    async def test_valid_sales_classification(self) -> None:
        """RouterAgent.classify() parses a sales intent."""
        payload = {
            "intent": "sales",
            "sentiment": "positive",
            "language": "en",
            "confidence": 0.82,
            "summary": "Customer wants to know about the Pro plan.",
        }
        groq_client = AsyncMock()
        groq_client.chat = AsyncMock(return_value=_make_groq_response(json.dumps(payload)))

        agent = RouterAgent(groq_client, _make_settings())
        result = await agent.classify("What features does the Pro plan include?")

        assert result.intent == "sales"
        assert result.sentiment == "positive"

    @pytest.mark.asyncio
    async def test_valid_general_classification(self) -> None:
        """RouterAgent.classify() parses a general (low-confidence) intent."""
        payload = {
            "intent": "general",
            "sentiment": "neutral",
            "language": "en",
            "confidence": 0.4,
            "summary": "Ambiguous greeting from customer.",
        }
        groq_client = AsyncMock()
        groq_client.chat = AsyncMock(return_value=_make_groq_response(json.dumps(payload)))

        agent = RouterAgent(groq_client, _make_settings())
        result = await agent.classify("Hi there!")

        assert result.intent == "general"
        assert result.confidence == 0.4

    @pytest.mark.asyncio
    async def test_invalid_json_raises_routing_error(self) -> None:
        """RouterAgent.classify() raises RoutingError when LLM returns invalid JSON."""
        groq_client = AsyncMock()
        groq_client.chat = AsyncMock(
            return_value=_make_groq_response("this is not json at all {{{")
        )

        agent = RouterAgent(groq_client, _make_settings())
        with pytest.raises(RoutingError) as exc_info:
            await agent.classify("Some message.")

        assert "invalid JSON" in str(exc_info.value).lower() or exc_info.value.message

    @pytest.mark.asyncio
    async def test_invalid_schema_raises_routing_error(self) -> None:
        """RouterAgent.classify() raises RoutingError when JSON does not match schema."""
        # Valid JSON but missing required fields / wrong enum value
        bad_payload = {
            "intent": "unknown_intent_value",
            "sentiment": "neutral",
            "language": "en",
            "confidence": 0.9,
            "summary": "Some summary.",
        }
        groq_client = AsyncMock()
        groq_client.chat = AsyncMock(
            return_value=_make_groq_response(json.dumps(bad_payload))
        )

        agent = RouterAgent(groq_client, _make_settings())
        with pytest.raises(RoutingError):
            await agent.classify("Some message.")

    @pytest.mark.asyncio
    async def test_llm_failure_raises_routing_error(self) -> None:
        """RouterAgent.classify() raises RoutingError when the LLM call itself fails."""
        groq_client = AsyncMock()
        groq_client.chat = AsyncMock(side_effect=RuntimeError("LLM connection error"))

        agent = RouterAgent(groq_client, _make_settings())
        with pytest.raises(RoutingError) as exc_info:
            await agent.classify("Some message.")

        assert "failed" in str(exc_info.value).lower() or exc_info.value.message

    @pytest.mark.asyncio
    async def test_confidence_boundary_values(self) -> None:
        """Classification accepts confidence values of exactly 0.0 and 1.0."""
        for confidence in [0.0, 1.0]:
            payload = {
                "intent": "billing",
                "sentiment": "neutral",
                "language": "en",
                "confidence": confidence,
                "summary": "A test summary.",
            }
            groq_client = AsyncMock()
            groq_client.chat = AsyncMock(
                return_value=_make_groq_response(json.dumps(payload))
            )
            agent = RouterAgent(groq_client, _make_settings())
            result = await agent.classify("test")
            assert result.confidence == confidence

    @pytest.mark.asyncio
    async def test_groq_client_receives_correct_kwargs(self) -> None:
        """RouterAgent passes response_format and the right temperature to Groq."""
        payload = {
            "intent": "billing",
            "sentiment": "neutral",
            "language": "en",
            "confidence": 0.8,
            "summary": "Test.",
        }
        groq_client = AsyncMock()
        groq_client.chat = AsyncMock(return_value=_make_groq_response(json.dumps(payload)))

        settings = _make_settings()
        agent = RouterAgent(groq_client, settings)
        await agent.classify("My invoice is wrong.")

        groq_client.chat.assert_awaited_once()
        call_kwargs = groq_client.chat.call_args
        assert call_kwargs.kwargs.get("response_format") == {"type": "json_object"}
        assert call_kwargs.kwargs.get("temperature") == settings.router_temperature
