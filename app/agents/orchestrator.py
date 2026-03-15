"""Support orchestrator — coordinates routing and specialist agents."""

import logging
import time

from app.agents.router_agent import RouterAgent
from app.agents.specialist.billing import BillingAgent
from app.agents.specialist.cancellation import CancellationAgent
from app.agents.specialist.sales import SalesAgent
from app.agents.specialist.technical import TechnicalAgent
from app.config import Settings
from app.core.groq_client import GroqLLMClient
from app.schemas.request import SupportRequest
from app.schemas.response import Classification, SupportResponse
from app.tools.registry import registry

logger = logging.getLogger(__name__)

def _build_fallback_replies(product_name: str) -> tuple[str, str]:
    """Return (english, portuguese) fallback reply strings for the given product."""
    en = (
        f"Hello! I'm the {product_name} support assistant. I'm not sure I fully understood "
        "your message. Could you please give me a bit more detail about what you need "
        "help with? For example:\n"
        "- A billing or invoice question\n"
        "- A technical issue or error\n"
        "- Information about our plans or pricing\n"
        "- Cancelling or pausing your account\n\n"
        "I'm here to help!"
    )
    pt = (
        f"Olá! Sou o assistente de suporte do {product_name}. Não consegui entender completamente "
        "a sua mensagem. Poderia dar mais detalhes sobre o que precisa?\n"
        "Por exemplo:\n"
        "- Dúvidas sobre fatura ou cobrança\n"
        "- Problema técnico ou código de erro\n"
        "- Informações sobre planos e preços\n"
        "- Cancelar ou pausar sua conta\n\n"
        "Estou aqui para ajudar!"
    )
    return en, pt


def _fallback_response(
    classification: Classification,
    start_time: float,
    session_id: str | None,
    fallback_en: str,
    fallback_pt: str,
) -> SupportResponse:
    """Build a generic fallback response for low-confidence or general intents.

    Args:
        classification: The classification returned by the router.
        start_time: ``time.time()`` value captured at the start of processing.
        session_id: Optional session identifier to echo back.
        fallback_en: English fallback reply string.
        fallback_pt: Portuguese fallback reply string.

    Returns:
        A :class:`~app.schemas.response.SupportResponse` with a generic reply.
    """
    lang = classification.language.lower()
    reply = fallback_pt if lang.startswith("pt") else fallback_en

    elapsed_ms = int((time.time() - start_time) * 1000)
    return SupportResponse(
        reply=reply,
        routing_info=classification,
        agent_used="fallback",
        tools_called=[],
        processing_time_ms=elapsed_ms,
        session_id=session_id,
    )


class SupportOrchestrator:
    """Coordinates the full support pipeline: routing → specialist → response.

    The orchestrator is designed to be instantiated once at application startup
    and reused across requests (it is stored in ``app.state``).

    Pipeline:
    1. The :class:`~app.agents.router_agent.RouterAgent` classifies the message.
    2. If confidence is below the threshold or intent is ``'general'``, a
       generic fallback response is returned.
    3. Otherwise the appropriate specialist agent handles the message using the
       function-calling loop.
    """

    def __init__(self, settings: Settings) -> None:
        """Initialise all agents and shared resources.

        Args:
            settings: Application settings used to configure all agents.
        """
        self.groq_client = GroqLLMClient(settings)
        self.router = RouterAgent(self.groq_client, settings)
        self.registry = registry
        self.threshold = settings.routing_confidence_threshold
        self._fallback_en, self._fallback_pt = _build_fallback_replies(settings.product_name)

        self.specialists = {
            "billing": BillingAgent(self.groq_client, self.registry, settings),
            "technical": TechnicalAgent(self.groq_client, self.registry, settings),
            "sales": SalesAgent(self.groq_client, self.registry, settings),
            "cancellation": CancellationAgent(self.groq_client, self.registry, settings),
        }

    async def handle_message(self, request: SupportRequest) -> SupportResponse:
        """Process an incoming support request end-to-end.

        Args:
            request: The validated support request from the API layer.

        Returns:
            A fully populated :class:`~app.schemas.response.SupportResponse`.

        Raises:
            RoutingError: Re-raised if the router agent fails catastrophically.
            AgentError: Re-raised if a specialist agent fails.
            ToolExecutionError: Re-raised if a tool fails.
        """
        start = time.time()

        # Step 1: classify the message
        classification = await self.router.classify(request.message)
        logger.info(
            "Routed message: intent=%s confidence=%.2f",
            classification.intent,
            classification.confidence,
        )

        # Step 2: decide whether to use a specialist or fall back
        if (
            classification.confidence < self.threshold
            or classification.intent == "general"
        ):
            logger.info(
                "Using fallback (confidence=%.2f threshold=%.2f intent=%s)",
                classification.confidence,
                self.threshold,
                classification.intent,
            )
            return _fallback_response(
                classification, start, request.session_id,
                self._fallback_en, self._fallback_pt,
            )

        # Step 3: delegate to the appropriate specialist
        specialist = self.specialists[classification.intent]
        agent_reply = await specialist.respond(request.message, classification)

        elapsed_ms = int((time.time() - start) * 1000)

        return SupportResponse(
            reply=agent_reply.content,
            routing_info=classification,
            agent_used=classification.intent,
            tools_called=agent_reply.tools_used,
            processing_time_ms=elapsed_ms,
            session_id=request.session_id,
        )
