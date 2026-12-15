"""Errors the services raise. They carry no upstream details, so nothing leaks to clients."""


class ModelError(Exception):
    """Base class for failures talking to the model."""


class ModelRateLimitedError(ModelError):
    """The deployment returned 429 even after the client's retries."""

    def __init__(self, retry_after_seconds: int | None) -> None:
        super().__init__("model rate limited")
        self.retry_after_seconds = retry_after_seconds


class ModelTimeoutError(ModelError):
    """The model did not answer within the configured timeout."""


class ModelUnavailableError(ModelError):
    """The model cannot be reached: network, credential, missing deployment or permissions."""


class ContentFilteredError(ModelError):
    """Foundry's content filters or Prompt Shields blocked the request."""


class UpstreamError(ModelError):
    """Any other unexpected response from the model service."""


class AgentOutputError(ModelError):
    """The agent answered, but not with JSON that matches our schema (or it stopped early)."""


class ConversationNotFoundError(ModelError):
    """The conversation id the caller sent does not exist (or has expired)."""
