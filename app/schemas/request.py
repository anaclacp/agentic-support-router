"""Request schemas for the support API."""

from pydantic import BaseModel, Field


class SupportRequest(BaseModel):
    """Incoming support chat request.

    Attributes:
        message: The customer's message. Must be between 1 and 2000 characters.
        session_id: Optional session identifier for conversation continuity.
        customer_id: Optional customer identifier used by specialist agents to
            look up account data.
    """

    message: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="The customer's support message.",
    )
    session_id: str | None = Field(
        default=None,
        description="Optional session identifier for conversation continuity.",
    )
    customer_id: str | None = Field(
        default=None,
        description="Optional customer identifier for account lookups.",
    )
