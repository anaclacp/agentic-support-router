"""FastAPI application entry point."""

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.agents.orchestrator import SupportOrchestrator
from app.api.routes.health import router as health_router
from app.api.routes.support import router as support_router
from app.config import get_settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan context manager.

    Initialises the :class:`~app.agents.orchestrator.SupportOrchestrator` once
    at startup and stores it in ``app.state`` so all request handlers can share
    it without re-creating the Groq client on every request.

    Args:
        app: The FastAPI application instance.

    Yields:
        Control back to FastAPI while the server is running.
    """
    settings = get_settings()
    logger.info("Starting agentic-support-router with model=%s", settings.model_name)
    app.state.orchestrator = SupportOrchestrator(settings)
    logger.info("SupportOrchestrator initialised successfully.")
    yield
    logger.info("Shutting down agentic-support-router.")


app = FastAPI(
    title="Agentic Support Router",
    description=(
    "Boilerplate para um sistema agentic de suporte ao cliente. "
    "Demonstra encadeamento de prompts (prompt chaining), roteamento dinâmico "
    "e function calling usando Groq.\n\n"
    "**Pipeline:**\n"
    "1. O Router Agent classifica a mensagem (intenção, sentimento e idioma).\n"
    "2. Um Specialist Agent é selecionado com base na intenção detectada.\n"
    "3. O especialista utiliza function calling para buscar dados antes de responder.\n\n"
    "**Padrões:** Prompt Chaining · Roteamento Dinâmico · Function Calling · Saída Estruturada\n\n"
    "Configure a identidade do seu produto por meio das variáveis "
    "`PRODUCT_NAME`, `PRODUCT_DESCRIPTION`, `SUPPORT_EMAIL`, `SALES_EMAIL` "
    "e `PRODUCT_URL` no arquivo `.env`."
    ),
    version="1.0.0",
    license_info={"name": "MIT"},
    lifespan=lifespan,
)

# ---------------------------------------------------------------------------
# Middleware
# ---------------------------------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------

app.include_router(health_router)
app.include_router(support_router)
