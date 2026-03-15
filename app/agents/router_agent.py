"""Router agent — classifies incoming support messages."""

import json
import logging

from app.config import Settings
from app.core.exceptions import RoutingError
from app.core.groq_client import GroqLLMClient
from app.schemas.response import Classification

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT_TEMPLATE = """\
You are a support message classification engine for {product_name}, {product_description}.

Your job is to analyse an incoming customer message and return a JSON object with EXACTLY these fields:

{{
  "intent": "<one of: billing, technical, sales, cancellation, general>",
  "sentiment": "<one of: positive, neutral, negative, frustrated, urgent>",
  "language": "<BCP-47 language code, e.g. 'pt-BR', 'en', 'es'>",
  "confidence": <float between 0.0 and 1.0>,
  "summary": "<one concise sentence summarising the customer's issue>"
}}

Intent definitions:
- billing: questions about invoices, payments, charges, plan billing, payment methods
- technical: bugs, errors, service outages, integrations not working, crashes, error codes
- sales: interest in upgrading, comparing plans, pricing questions, new feature enquiries
- cancellation: wanting to cancel, thinking of leaving, dissatisfied and considering departure
- general: greetings, unclear messages, or anything that does not fit the above categories

Rules:
- Return ONLY the JSON object. Do not add any explanation or markdown.
- Set confidence below 0.6 if the message is ambiguous or could fit multiple intents.
- Always detect the language from the message content, not from any instruction language.
"""


class RouterAgent:
    """Classifies incoming support messages using an LLM with structured output.

    The router uses ``response_format={"type": "json_object"}`` to ensure the
    model always returns a valid JSON object that can be parsed into a
    :class:`~app.schemas.response.Classification`.
    """

    def __init__(self, groq_client: GroqLLMClient, settings: Settings) -> None:
        """Initialise the router agent.

        Args:
            groq_client: Async Groq LLM client.
            settings: Application settings (used for temperature and product identity).
        """
        self.client = groq_client
        self.temperature = settings.router_temperature
        self._system_prompt = _SYSTEM_PROMPT_TEMPLATE.format(
            product_name=settings.product_name,
            product_description=settings.product_description,
        )

    async def classify(self, message: str) -> Classification:
        """Classify a customer support message.

        Args:
            message: The raw customer message to classify.

        Returns:
            A :class:`~app.schemas.response.Classification` with intent,
            sentiment, language, confidence and summary.

        Raises:
            RoutingError: If the LLM returns invalid JSON or the parsed data
                does not conform to the :class:`~app.schemas.response.Classification`
                schema.
        """
        messages = [
            {"role": "system", "content": self._system_prompt},
            {"role": "user", "content": message},
        ]

        try:
            response = await self.client.chat(
                messages=messages,
                response_format={"type": "json_object"},
                temperature=self.temperature,
            )
            content = response.choices[0].message.content
            logger.debug("Router raw response: %s", content)
        except Exception as exc:
            raise RoutingError(
                "LLM request failed during classification.",
                details=str(exc),
            ) from exc

        try:
            data = json.loads(content)
        except json.JSONDecodeError as exc:
            raise RoutingError(
                "Router returned invalid JSON.",
                details={"raw": content, "error": str(exc)},
            ) from exc

        try:
            classification = Classification.model_validate(data)
        except Exception as exc:
            raise RoutingError(
                "Router response does not match the Classification schema.",
                details={"parsed": data, "error": str(exc)},
            ) from exc

        logger.info(
            "Classified message as intent=%s confidence=%.2f sentiment=%s",
            classification.intent,
            classification.confidence,
            classification.sentiment,
        )
        return classification
