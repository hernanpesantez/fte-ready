"""Send one message to the model deployment and return its text reply."""

import logging

import openai
from azure.core.exceptions import ClientAuthenticationError
from openai import AsyncOpenAI

from api.services.exceptions import (
    ContentFilteredError,
    ModelRateLimitedError,
    ModelTimeoutError,
    ModelUnavailableError,
    UpstreamError,
)

logger = logging.getLogger(__name__)


class ChatService:
    def __init__(self, client: AsyncOpenAI, deployment: str, max_output_tokens: int) -> None:
        self._client = client
        self._deployment = deployment
        self._max_output_tokens = max_output_tokens

    async def reply(self, message: str) -> str:
        try:
            response = await self._client.responses.create(
                model=self._deployment,  # the deployment name, not the model name
                input=message,
                max_output_tokens=self._max_output_tokens,
                # Stateless endpoint: don't keep the conversation on the service side.
                store=False,
            )
        except openai.RateLimitError as exc:
            # Only reached after the client's own retries ran out.
            retry_after = _retry_after_seconds(exc.response.headers.get("retry-after"))
            logger.warning("Model rate limited after retries", extra={"retry_after": retry_after})
            raise ModelRateLimitedError(retry_after) from exc
        except openai.APITimeoutError as exc:  # subclass of APIConnectionError: check first
            logger.warning("Model call timed out")
            raise ModelTimeoutError from exc
        except openai.APIConnectionError as exc:
            logger.error("Cannot reach the model endpoint", extra={"error": type(exc).__name__})
            raise ModelUnavailableError from exc
        except ClientAuthenticationError as exc:
            # DefaultAzureCredential found no identity (not signed in, wrong AZURE_CLIENT_ID).
            logger.error("Could not get a Microsoft Entra ID token", exc_info=exc)
            raise ModelUnavailableError from exc
        except openai.BadRequestError as exc:
            # AI-103 (responsible AI): content filters and Prompt Shields answer 400
            # with the code "content_filter".
            if exc.code == "content_filter":
                logger.info("Request blocked by content filtering")
                raise ContentFilteredError from exc
            logger.error("Model rejected the request", extra={"status_code": exc.status_code})
            raise UpstreamError from exc
        except (
            openai.AuthenticationError,
            openai.PermissionDeniedError,
            openai.NotFoundError,
        ) as exc:
            # 401/403: the identity lacks the Foundry User role. 404: wrong deployment name.
            logger.error("Model access failed", extra={"status_code": exc.status_code})
            raise ModelUnavailableError from exc
        except openai.APIStatusError as exc:
            logger.error("Unexpected model response", extra={"status_code": exc.status_code})
            raise UpstreamError from exc

        return response.output_text


def _retry_after_seconds(header: str | None) -> int | None:
    if header is None:
        return None
    try:
        return max(1, round(float(header)))
    except ValueError:
        return None  # an HTTP date; clients can fall back to their own backoff
