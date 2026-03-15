"""Response schemas for the support API."""

from typing import Any, Literal

from pydantic import BaseModel, Field


class ToolCall(BaseModel):
    """Represents a single tool invocation made by a specialist agent.

    Attributes:
        name: The registered name of the tool that was called.
        arguments: The keyword arguments passed to the tool.
    """

    name: str = Field(..., description="Name of the tool that was called.")
    arguments: dict[str, Any] = Field(
        ..., description="Arguments passed to the tool."
    )


class Classification(BaseModel):
    """Result of the router agent's message classification.

    Attributes:
        intent: Detected support intent category.
        sentiment: Detected customer sentiment.
        language: BCP-47 language code of the message, e.g. ``'pt-BR'``, ``'en'``.
        confidence: Confidence score between 0.0 and 1.0.
        summary: One-sentence summary of the customer's issue.
    """

    intent: Literal["billing", "technical", "sales", "cancellation", "general"] = Field(
        ..., description="Detected support intent category."
    )
    sentiment: Literal["positive", "neutral", "negative", "frustrated", "urgent"] = Field(
        ..., description="Detected customer sentiment."
    )
    language: str = Field(
        ..., description="BCP-47 language code of the message, e.g. 'pt-BR'."
    )
    confidence: float = Field(
        ..., ge=0.0, le=1.0, description="Routing confidence score."
    )
    summary: str = Field(
        ..., description="One-sentence summary of the customer's issue."
    )


class SupportResponse(BaseModel):
    """Final response returned by the support orchestrator.

    Attributes:
        reply: The natural-language reply to send to the customer.
        routing_info: Classification metadata produced by the router agent.
        agent_used: Name of the specialist agent (or ``'fallback'``) that
            generated the reply.
        tools_called: Ordered list of tool calls made during the response.
        processing_time_ms: End-to-end processing time in milliseconds.
        session_id: Echoed session identifier from the request, if provided.
    """

    reply: str = Field(..., description="Natural-language reply for the customer.")
    routing_info: Classification = Field(
        ..., description="Classification metadata from the router agent."
    )
    agent_used: str = Field(
        ..., description="Name of the agent that generated the reply."
    )
    tools_called: list[ToolCall] = Field(
        default_factory=list,
        description="Ordered list of tool calls made during the response.",
    )
    processing_time_ms: int = Field(
        ..., description="End-to-end processing time in milliseconds."
    )
    session_id: str | None = Field(
        default=None,
        description="Session identifier echoed from the request.",
    )
