"""Turn service errors into clean JSON responses. No stack traces or upstream details."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from api.logging_config import request_id_var
from api.schemas import ErrorDetail, ErrorResponse
from api.services.exceptions import (
    AgentOutputError,
    ContentFilteredError,
    ConversationNotFoundError,
    ModelError,
    ModelRateLimitedError,
    ModelTimeoutError,
    ModelUnavailableError,
)

# exception type -> (HTTP status, error code, message shown to the caller)
_MODEL_ERRORS: dict[type[ModelError], tuple[int, str, str]] = {
    ContentFilteredError: (
        400,
        "content_filtered",
        "The message was blocked by content safety filters.",
    ),
    ConversationNotFoundError: (
        404,
        "conversation_not_found",
        "That conversation does not exist or has expired. Start a new one.",
    ),
    ModelRateLimitedError: (429, "rate_limited", "The model is busy. Try again shortly."),
    AgentOutputError: (
        502,
        "invalid_agent_output",
        "The agent's answer did not match the expected format. Try again.",
    ),
    ModelTimeoutError: (504, "model_timeout", "The model took too long to answer."),
    ModelUnavailableError: (503, "model_unavailable", "The model is not available right now."),
}
_DEFAULT_MODEL_ERROR = (502, "upstream_error", "The model service returned an unexpected error.")


def _error_response(status: int, code: str, message: str) -> JSONResponse:
    body = ErrorResponse(
        error=ErrorDetail(code=code, message=message),
        request_id=request_id_var.get(),
    )
    return JSONResponse(status_code=status, content=body.model_dump())


async def handle_model_error(_: Request, exc: Exception) -> JSONResponse:
    status, code, message = _MODEL_ERRORS.get(type(exc), _DEFAULT_MODEL_ERROR)  # type: ignore[arg-type]
    response = _error_response(status, code, message)
    if isinstance(exc, ModelRateLimitedError) and exc.retry_after_seconds is not None:
        response.headers["Retry-After"] = str(exc.retry_after_seconds)
    return response


def internal_error_response() -> JSONResponse:
    """For bugs: the details go to the log, the caller gets a generic message."""
    return _error_response(500, "internal_error", "Something went wrong.")


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(ModelError, handle_model_error)
