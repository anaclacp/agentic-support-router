"""Custom exceptions for the agentic support router."""

from typing import Any


class SupportRouterError(Exception):
    """Base exception for all support router errors.

    Attributes:
        message: Human-readable description of the error.
        details: Optional additional context about the error.
    """

    def __init__(self, message: str, details: Any | None = None) -> None:
        """Initialise the base error.

        Args:
            message: Human-readable description of the error.
            details: Optional additional context about the error.
        """
        super().__init__(message)
        self.message = message
        self.details = details

    def __str__(self) -> str:
        """Return a string representation of the error."""
        if self.details:
            return f"{self.message} | details: {self.details}"
        return self.message


class RoutingError(SupportRouterError):
    """Raised when the router agent fails to classify a message.

    This can happen when the LLM returns malformed JSON, an unexpected
    intent value, or any other classification failure.
    """


class AgentError(SupportRouterError):
    """Raised when a specialist agent encounters an unrecoverable error.

    This covers failures in the function-calling loop, unexpected LLM
    responses, and any other specialist-level processing errors.
    """


class ToolExecutionError(SupportRouterError):
    """Raised when a tool fails during execution inside an agent.

    Attributes:
        tool_name: Name of the tool that failed.
    """

    def __init__(
        self, message: str, tool_name: str, details: Any | None = None
    ) -> None:
        """Initialise the tool execution error.

        Args:
            message: Human-readable description of the error.
            tool_name: Name of the tool that raised the error.
            details: Optional additional context.
        """
        super().__init__(message, details)
        self.tool_name = tool_name

    def __str__(self) -> str:
        """Return a string representation including the tool name."""
        base = f"[{self.tool_name}] {self.message}"
        if self.details:
            return f"{base} | details: {self.details}"
        return base
