"""Turn errors from the OpenAI client (and Entra ID sign-in) into our own ModelError types.

Shared by every service that calls Foundry through the OpenAI-compatible endpoint, so the
chat route and the agent routes answer the same failure with the same HTTP response.
"""

import logging

import openai
from azure.core.exceptions import ClientAuthenticationError

from api.services.exceptions import (
    ContentFilteredError,
    ModelError,
    ModelRateLimitedError,
    ModelTimeoutError,
    ModelUnavailableError,
    UpstreamError,
)

logger = logging.getLogger(__name__)


def translate_error(exc: Exception) -> ModelError | None:
    """Return the ModelError for a known failure, or None if `exc` is not one we handle."""
    if isinstance(exc, openai.RateLimitError):
        # Only reached after the client's own retries ran out.
        retry_after = retry_after_seconds(exc.response.headers.get("retry-after"))
        logger.warning("Model rate limited after retries", extra={"retry_after": retry_after})
        return ModelRateLimitedError(retry_after)
    if isinstance(exc, openai.APITimeoutError):  # subclass of APIConnectionError: check first
        logger.warning("Model call timed out")
        return ModelTimeoutError()
    if isinstance(exc, openai.APIConnectionError):
        logger.error("Cannot reach the model endpoint", extra={"error": type(exc).__name__})
        return ModelUnavailableError()
    if isinstance(exc, ClientAuthenticationError):
        # DefaultAzureCredential found no identity (not signed in, wrong AZURE_CLIENT_ID).
        logger.error("Could not get a Microsoft Entra ID token", exc_info=exc)
        return ModelUnavailableError()
    if isinstance(exc, openai.BadRequestError):
        # AI-103 (responsible AI): content filters and Prompt Shields answer 400
        # with the code "content_filter".
        if exc.code == "content_filter":
            logger.info("Request blocked by content filtering")
            return ContentFilteredError()
        logger.error("Model rejected the request", extra={"status_code": exc.status_code})
        return UpstreamError()
    if isinstance(
        exc, openai.AuthenticationError | openai.PermissionDeniedError | openai.NotFoundError
    ):
        # 401/403: the identity lacks the Foundry User role.
        # 404: wrong deployment name, or an agent that was never created.
        logger.error("Model access failed", extra={"status_code": exc.status_code})
        return ModelUnavailableError()
    if isinstance(exc, openai.APIStatusError):
        logger.error("Unexpected model response", extra={"status_code": exc.status_code})
        return UpstreamError()
    return None


def retry_after_seconds(header: str | None) -> int | None:
    if header is None:
        return None
    try:
        return max(1, round(float(header)))
    except ValueError:
        return None  # an HTTP date; clients can fall back to their own backoff
