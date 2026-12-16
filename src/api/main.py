"""App factory and lifespan. Run with: uvicorn api.main:create_app --factory --reload"""

import logging
import re
import time
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response

from api.config import Settings, get_settings
from api.errors import internal_error_response, register_exception_handlers
from api.logging_config import configure_logging, request_id_var
from api.routers import chat, health, plan_coach
from api.services.chat import ChatService
from api.services.foundry import create_foundry_clients
from api.services.plan_coach import PlanCoachService
from api.services.readiness import ReadinessService

logger = logging.getLogger("api")

_REQUEST_ID_HEADER = "X-Request-ID"
_VALID_REQUEST_ID = re.compile(r"^[A-Za-z0-9._-]{1,64}$")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Create one set of Foundry clients at startup and close them at shutdown.

    Reusing one client keeps connections and tokens cached instead of rebuilding
    them on every request.
    """
    settings: Settings = app.state.settings
    clients = create_foundry_clients(settings)
    app.state.chat_service = ChatService(
        clients.openai, settings.foundry_model_deployment_name, settings.max_output_tokens
    )
    # Only calls the agent. Creating agent versions is a separate, explicit step (see cli.py).
    app.state.plan_coach_service = PlanCoachService(
        clients.openai,
        settings.plan_coach_agent_name,
        settings.plan_coach_agent_version,
        format_retries=settings.plan_coach_format_retries,
    )
    app.state.readiness_service = ReadinessService(
        clients.project, settings.foundry_model_deployment_name, settings.readiness_timeout_seconds
    )
    logger.info("Started", extra={"deployment": settings.foundry_model_deployment_name})
    try:
        yield
    finally:
        await clients.aclose()
        logger.info("Stopped")


async def request_context(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """Give every request an id (reuse the caller's if valid), echo it back, log the call."""
    incoming = request.headers.get(_REQUEST_ID_HEADER, "")
    request_id = incoming if _VALID_REQUEST_ID.match(incoming) else uuid.uuid4().hex
    token = request_id_var.set(request_id)
    start = time.perf_counter()
    status_code = 500
    try:
        try:
            response = await call_next(request)
        except Exception:
            logger.exception("Unhandled error")
            response = internal_error_response()
        status_code = response.status_code
        response.headers[_REQUEST_ID_HEADER] = request_id
        return response
    finally:
        logger.info(
            "Request handled",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status_code": status_code,
                "duration_ms": round((time.perf_counter() - start) * 1000, 1),
            },
        )
        request_id_var.reset(token)


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the app. Settings are read here, so importing this module needs no env vars."""
    settings = settings or get_settings()
    configure_logging(settings.log_level)

    app = FastAPI(title="FTE Ready API", version="0.1.0", lifespan=lifespan)
    app.state.settings = settings
    app.middleware("http")(request_context)
    register_exception_handlers(app)
    app.include_router(health.router)
    app.include_router(chat.router)
    app.include_router(plan_coach.router)
    return app
