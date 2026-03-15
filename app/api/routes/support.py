"""Support chat endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Request

from app.agents.orchestrator import SupportOrchestrator
from app.core.exceptions import AgentError, RoutingError, ToolExecutionError
from app.schemas.request import SupportRequest
from app.schemas.response import SupportResponse

router = APIRouter(prefix="/support", tags=["support"])


def get_orchestrator(request: Request) -> SupportOrchestrator:
    """FastAPI dependency that returns the shared orchestrator from app state.

    Args:
        request: The current FastAPI request (provides access to ``app.state``).

    Returns:
        The :class:`~app.agents.orchestrator.SupportOrchestrator` instance
        created at application startup.
    """
    return request.app.state.orchestrator


@router.post(
    "/chat",
    response_model=SupportResponse,
    summary="Send a support message",
    description=(
        "Send a customer support message. The request is automatically "
        "classified and routed to the appropriate specialist agent, which "
        "may call tools before generating a reply."
    ),
)
async def chat(
    request: SupportRequest,
    orchestrator: SupportOrchestrator = Depends(get_orchestrator),
) -> SupportResponse:
    """Handle an incoming support chat message.

    Args:
        request: The validated support request body.
        orchestrator: Injected support orchestrator.

    Returns:
        A :class:`~app.schemas.response.SupportResponse` with the agent's reply
        and routing metadata.

    Raises:
        HTTPException: 422 for routing failures, 500 for agent or tool errors.
    """
    try:
        return await orchestrator.handle_message(request)
    except RoutingError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except (AgentError, ToolExecutionError) as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get(
    "/agents",
    summary="List available agents",
    description="Returns the available specialist agents and the tools each one can use.",
)
async def list_agents() -> dict:
    """List all available specialist agents and their registered tools.

    Returns:
        A dict mapping agent names to their tool lists and a short description.
    """
    return {
        "agents": {
            "billing": {
                "description": "Handles invoices, payment methods, and subscription plan queries.",
                "tools": ["get_customer_plan", "get_invoice", "get_payment_methods"],
            },
            "technical": {
                "description": "Diagnoses errors, checks service status and identifies known issues.",
                "tools": ["check_service_status", "get_known_issues", "get_error_details"],
            },
            "sales": {
                "description": "Assists with plan comparisons, upgrades and active promotions.",
                "tools": ["get_available_plans", "get_promotions", "compare_plans"],
            },
            "cancellation": {
                "description": "Manages retention offers and processes cancellation requests.",
                "tools": [
                    "get_retention_offers",
                    "get_cancellation_policy",
                    "process_cancellation",
                ],
            },
            "fallback": {
                "description": (
                    "Generic fallback used when classification confidence is low "
                    "or the intent is 'general'."
                ),
                "tools": [],
            },
        },
        "routing": {
            "model": "llama-3.3-70b-versatile",
            "strategy": "prompt_chaining",
            "confidence_threshold": 0.6,
        },
    }
