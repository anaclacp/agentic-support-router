"""Async wrapper around the Groq SDK client."""

from typing import Any

from groq import AsyncGroq

from app.config import Settings


class GroqLLMClient:
    """Thin async wrapper over the Groq AsyncGroq client.

    Only passes optional parameters to the Groq API when they are not None,
    because the Groq SDK rejects explicitly-None fields.
    """

    def __init__(self, settings: Settings) -> None:
        """Initialise the client with application settings.

        Args:
            settings: Application settings containing the API key and model name.
        """
        self._client = AsyncGroq(api_key=settings.groq_api_key)
        self._model = settings.model_name

    async def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        tool_choice: str | dict[str, Any] = "auto",
        response_format: dict[str, str] | None = None,
        temperature: float = 0.1,
    ) -> Any:
        """Send a chat completion request to the Groq API.

        Optional parameters are only forwarded when they are not None so that
        the Groq SDK does not reject null-valued fields.

        Args:
            messages: List of chat messages in OpenAI format.
            tools: Optional list of tool schemas in OpenAI/Groq format.
            tool_choice: Tool choice strategy; ignored when tools is None.
            response_format: Optional response format dict, e.g. ``{"type": "json_object"}``.
            temperature: Sampling temperature for the completion.

        Returns:
            The raw Groq ChatCompletion response object.
        """
        kwargs: dict[str, Any] = {
            "model": self._model,
            "messages": messages,
            "temperature": temperature,
        }

        if tools is not None:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = tool_choice

        if response_format is not None:
            kwargs["response_format"] = response_format

        return await self._client.chat.completions.create(**kwargs)
