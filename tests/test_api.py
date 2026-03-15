"""Tests for the FastAPI endpoints using TestClient with a mocked orchestrator."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.core.exceptions import AgentError, RoutingError
from app.main import app
from app.schemas.response import Classification, SupportResponse, ToolCall


def _make_classification(
    intent: str = "billing",
    sentiment: str = "neutral",
    language: str = "en",
    confidence: float = 0.9,
    summary: str = "Customer has a billing question.",
) -> Classification:
    """Build a Classification object for use in tests."""
    return Classification(
        intent=intent,  # type: ignore[arg-type]
        sentiment=sentiment,  # type: ignore[arg-type]
        language=language,
        confidence=confidence,
        summary=summary,
    )


def _make_support_response(
    reply: str = "Your plan is Pro.",
    agent_used: str = "billing",
    tools_called: list[ToolCall] | None = None,
    session_id: str | None = None,
) -> SupportResponse:
    """Build a SupportResponse for use in mock return values."""
    return SupportResponse(
        reply=reply,
        routing_info=_make_classification(intent=agent_used if agent_used != "fallback" else "general"),
        agent_used=agent_used,
        tools_called=tools_called or [],
        processing_time_ms=42,
        session_id=session_id,
    )


@pytest.fixture()
def mock_orchestrator() -> MagicMock:
    """Create a mock SupportOrchestrator with an async handle_message method."""
    orchestrator = MagicMock()
    orchestrator.handle_message = AsyncMock(
        return_value=_make_support_response()
    )
    return orchestrator


@pytest.fixture()
def client(mock_orchestrator: MagicMock) -> TestClient:
    """Create a TestClient with the mock orchestrator injected into app.state."""
    app.state.orchestrator = mock_orchestrator
    return TestClient(app)


# ---------------------------------------------------------------------------
# Health endpoint
# ---------------------------------------------------------------------------


class TestHealthEndpoint:
    """Tests for GET /health."""

    def test_health_returns_200_with_valid_env(self, client: TestClient) -> None:
        """GET /health should return 200 when settings can be loaded."""
        with patch("app.api.routes.health.get_settings") as mock_get_settings:
            mock_settings = MagicMock()
            mock_settings.model_name = "llama-3.3-70b-versatile"
            mock_get_settings.return_value = mock_settings

            response = client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "model" in data

    def test_health_response_structure(self, client: TestClient) -> None:
        """GET /health response must contain 'status' and 'model' keys."""
        with patch("app.api.routes.health.get_settings") as mock_get_settings:
            mock_settings = MagicMock()
            mock_settings.model_name = "llama-3.3-70b-versatile"
            mock_get_settings.return_value = mock_settings

            response = client.get("/health")

        assert response.status_code == 200
        keys = set(response.json().keys())
        assert {"status", "model"}.issubset(keys)


# ---------------------------------------------------------------------------
# POST /support/chat
# ---------------------------------------------------------------------------


class TestSupportChatEndpoint:
    """Tests for POST /support/chat."""

    def test_valid_request_returns_200(
        self, client: TestClient, mock_orchestrator: MagicMock
    ) -> None:
        """A well-formed request should return 200 with a SupportResponse body."""
        mock_orchestrator.handle_message = AsyncMock(
            return_value=_make_support_response(reply="Here is your billing info.")
        )

        response = client.post(
            "/support/chat",
            json={"message": "What is my current plan?", "customer_id": "C001"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["reply"] == "Here is your billing info."
        assert data["agent_used"] == "billing"

    def test_response_contains_required_fields(
        self, client: TestClient, mock_orchestrator: MagicMock
    ) -> None:
        """The response body must contain all SupportResponse fields."""
        response = client.post(
            "/support/chat",
            json={"message": "Hello!"},
        )
        assert response.status_code == 200
        data = response.json()
        required_keys = {
            "reply",
            "routing_info",
            "agent_used",
            "tools_called",
            "processing_time_ms",
        }
        assert required_keys.issubset(set(data.keys()))

    def test_session_id_is_echoed_back(
        self, client: TestClient, mock_orchestrator: MagicMock
    ) -> None:
        """When a session_id is provided, it should be echoed in the response."""
        mock_orchestrator.handle_message = AsyncMock(
            return_value=_make_support_response(session_id="sess-42")
        )

        response = client.post(
            "/support/chat",
            json={"message": "Hello!", "session_id": "sess-42"},
        )

        assert response.status_code == 200
        assert response.json()["session_id"] == "sess-42"

    def test_tools_called_included_in_response(
        self, client: TestClient, mock_orchestrator: MagicMock
    ) -> None:
        """Tool call metadata should appear in the response when tools were used."""
        tools = [ToolCall(name="get_customer_plan", arguments={"customer_id": "C001"})]
        mock_orchestrator.handle_message = AsyncMock(
            return_value=_make_support_response(tools_called=tools)
        )

        response = client.post(
            "/support/chat",
            json={"message": "What is my plan?", "customer_id": "C001"},
        )

        assert response.status_code == 200
        tools_called = response.json()["tools_called"]
        assert len(tools_called) == 1
        assert tools_called[0]["name"] == "get_customer_plan"

    def test_empty_message_returns_422(self, client: TestClient) -> None:
        """An empty message string should fail Pydantic validation with 422."""
        response = client.post("/support/chat", json={"message": ""})
        assert response.status_code == 422

    def test_message_too_long_returns_422(self, client: TestClient) -> None:
        """A message exceeding 2000 characters should return 422."""
        response = client.post(
            "/support/chat",
            json={"message": "x" * 2001},
        )
        assert response.status_code == 422

    def test_missing_message_field_returns_422(self, client: TestClient) -> None:
        """A request body without the required 'message' field returns 422."""
        response = client.post("/support/chat", json={"session_id": "abc"})
        assert response.status_code == 422

    def test_routing_error_returns_422(
        self, client: TestClient, mock_orchestrator: MagicMock
    ) -> None:
        """A RoutingError raised by the orchestrator should result in HTTP 422."""
        mock_orchestrator.handle_message = AsyncMock(
            side_effect=RoutingError("Classification failed.")
        )

        response = client.post(
            "/support/chat",
            json={"message": "Hello?"},
        )

        assert response.status_code == 422
        assert "Classification failed" in response.json()["detail"]

    def test_agent_error_returns_500(
        self, client: TestClient, mock_orchestrator: MagicMock
    ) -> None:
        """An AgentError raised by the orchestrator should result in HTTP 500."""
        mock_orchestrator.handle_message = AsyncMock(
            side_effect=AgentError("Specialist agent crashed.")
        )

        response = client.post(
            "/support/chat",
            json={"message": "Help me!"},
        )

        assert response.status_code == 500
        assert "Specialist agent crashed" in response.json()["detail"]

    def test_orchestrator_is_called_with_correct_message(
        self, client: TestClient, mock_orchestrator: MagicMock
    ) -> None:
        """The orchestrator should receive the exact message sent by the client."""
        mock_orchestrator.handle_message = AsyncMock(
            return_value=_make_support_response()
        )

        client.post(
            "/support/chat",
            json={"message": "I need help with my invoice.", "customer_id": "C001"},
        )

        mock_orchestrator.handle_message.assert_awaited_once()
        call_arg = mock_orchestrator.handle_message.call_args[0][0]
        assert call_arg.message == "I need help with my invoice."
        assert call_arg.customer_id == "C001"


# ---------------------------------------------------------------------------
# GET /support/agents
# ---------------------------------------------------------------------------


class TestListAgentsEndpoint:
    """Tests for GET /support/agents."""

    def test_returns_200(self, client: TestClient) -> None:
        """GET /support/agents should return 200."""
        response = client.get("/support/agents")
        assert response.status_code == 200

    def test_response_contains_all_agents(self, client: TestClient) -> None:
        """The agents dict should include billing, technical, sales, cancellation and fallback."""
        response = client.get("/support/agents")
        agents = response.json()["agents"]
        expected = {"billing", "technical", "sales", "cancellation", "fallback"}
        assert expected.issubset(set(agents.keys()))

    def test_billing_agent_has_correct_tools(self, client: TestClient) -> None:
        """The billing agent should list its three tools."""
        response = client.get("/support/agents")
        billing_tools = set(response.json()["agents"]["billing"]["tools"])
        assert billing_tools == {
            "get_customer_plan",
            "get_invoice",
            "get_payment_methods",
        }

    def test_routing_metadata_present(self, client: TestClient) -> None:
        """The response should include routing configuration metadata."""
        response = client.get("/support/agents")
        data = response.json()
        assert "routing" in data
        assert "confidence_threshold" in data["routing"]
