"""Base class for all specialist agents."""

import json
import logging
from abc import ABC, abstractmethod

from pydantic import BaseModel

from app.config import Settings
from app.core.exceptions import AgentError
from app.core.groq_client import GroqLLMClient
from app.schemas.response import Classification, ToolCall
from app.tools.registry import ToolRegistry

logger = logging.getLogger(__name__)


class AgentReply(BaseModel):
    """Result returned by a specialist agent.

    Attributes:
        content: The natural-language reply to send to the customer.
        tools_used: Ordered list of tool calls made during the response.
    """

    content: str
    tools_used: list[ToolCall]


class BaseSpecialistAgent(ABC):
    """Abstract base for all specialist agents.

    Subclasses must declare :attr:`tool_names` and implement
    :attr:`system_prompt`.  The :meth:`respond` method implements the
    full function-calling loop: it sends the user message with tools,
    executes any requested tool calls, feeds the results back to the model,
    and repeats until the model returns a plain text reply or the maximum
    number of iterations is reached.
    """

    tool_names: list[str] = []

    def __init__(
        self,
        groq_client: GroqLLMClient,
        registry: ToolRegistry,
        settings: Settings,
    ) -> None:
        """Initialise the specialist agent.

        Args:
            groq_client: Async Groq LLM client.
            registry: Tool registry used to execute function calls.
            settings: Application settings (temperature, max iterations).
        """
        self.client = groq_client
        self.registry = registry
        self.settings = settings
        self.temperature = settings.specialist_temperature
        self.max_iterations = settings.max_tool_iterations

    @property
    @abstractmethod
    def system_prompt(self) -> str:
        """System prompt that defines the agent's persona and instructions."""

    async def respond(
        self,
        message: str,
        classification: Classification,
    ) -> AgentReply:
        """Generate a reply using the function-calling loop.

        The loop works as follows:

        1. Build the initial message list (system prompt + user message).
        2. Fetch the tool schemas for this agent's declared tools.
        3. Call the LLM with the tools attached.
        4. If the model requests tool calls:

           a. Execute each tool via the registry.
           b. Append the assistant message (which contains the tool_calls) to
              the history.
           c. Append a ``role="tool"`` message for each result.
           d. Loop back to step 3.

        5. Stop when the model returns a plain text reply or when
           ``max_tool_iterations`` is reached.

        Args:
            message: The raw customer message.
            classification: Classification metadata from the router agent
                (available for future personalisation).

        Returns:
            An :class:`AgentReply` with the final text content and every tool
            call that was made.

        Raises:
            AgentError: If the LLM call fails or the loop does not produce a
                usable text reply.
        """
        tools = self.registry.get_schemas(self.tool_names)

        messages: list[dict] = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": message},
        ]

        all_tool_calls: list[ToolCall] = []
        iterations = 0

        while iterations < self.max_iterations:
            iterations += 1
            logger.debug(
                "%s: iteration %d/%d",
                self.__class__.__name__,
                iterations,
                self.max_iterations,
            )

            try:
                response = await self.client.chat(
                    messages=messages,
                    tools=tools if tools else None,
                    temperature=self.temperature,
                )
            except Exception as exc:
                raise AgentError(
                    f"{self.__class__.__name__} LLM request failed.",
                    details=str(exc),
                ) from exc

            choice = response.choices[0]
            assistant_message = choice.message

            # Check for tool calls
            tool_calls = getattr(assistant_message, "tool_calls", None)
            if not tool_calls:
                # Model gave a final text reply — we are done
                content = assistant_message.content or ""
                if not content.strip():
                    raise AgentError(
                        f"{self.__class__.__name__} returned an empty reply.",
                    )
                return AgentReply(content=content, tools_used=all_tool_calls)

            # --- Execute tool calls ---

            # Append the assistant turn (with tool_calls) to the history.
            # We reconstruct it as a plain dict to stay framework-agnostic.
            assistant_dict: dict = {
                "role": "assistant",
                "content": assistant_message.content or "",
                "tool_calls": [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments,
                        },
                    }
                    for tc in tool_calls
                ],
            }
            messages.append(assistant_dict)

            # Execute each tool and collect results
            for tc in tool_calls:
                tool_name = tc.function.name
                try:
                    arguments = json.loads(tc.function.arguments)
                except json.JSONDecodeError as exc:
                    raise AgentError(
                        f"Could not parse arguments for tool '{tool_name}'.",
                        details={"raw": tc.function.arguments, "error": str(exc)},
                    ) from exc

                logger.info(
                    "%s: executing tool '%s' with args %s",
                    self.__class__.__name__,
                    tool_name,
                    arguments,
                )

                tool_result = await self.registry.execute(tool_name, arguments)

                all_tool_calls.append(ToolCall(name=tool_name, arguments=arguments))

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": tool_result,
                    }
                )

        # If we exit the loop because of max_iterations, make one final call
        # without tools to force a text reply.
        logger.warning(
            "%s: reached max_tool_iterations (%d), forcing final reply.",
            self.__class__.__name__,
            self.max_iterations,
        )
        try:
            final_response = await self.client.chat(
                messages=messages,
                temperature=self.temperature,
            )
            content = final_response.choices[0].message.content or ""
        except Exception as exc:
            raise AgentError(
                f"{self.__class__.__name__} failed on final reply after max iterations.",
                details=str(exc),
            ) from exc

        if not content.strip():
            raise AgentError(
                f"{self.__class__.__name__} returned an empty reply after max iterations.",
            )

        return AgentReply(content=content, tools_used=all_tool_calls)
