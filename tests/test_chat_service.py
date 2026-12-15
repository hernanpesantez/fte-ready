"""ChatService against a real AsyncOpenAI client whose HTTP calls are answered locally.

This exercises the SDK's own retry logic (429 + Retry-After) without any network or Azure.
"""

import json
from collections.abc import Callable

import httpx2
import pytest
from openai import AsyncOpenAI

from api.services.chat import ChatService
from api.services.exceptions import (
    ContentFilteredError,
    ModelRateLimitedError,
    ModelTimeoutError,
    ModelUnavailableError,
    UpstreamError,
)

Handler = Callable[[httpx2.Request], httpx2.Response]


def response_body(text: str) -> dict[str, object]:
    return {
        "id": "resp_1",
        "object": "response",
        "created_at": 0,
        "model": "gpt-4.1-mini",
        "status": "completed",
        "output": [
            {
                "type": "message",
                "id": "msg_1",
                "role": "assistant",
                "status": "completed",
                "content": [{"type": "output_text", "text": text, "annotations": []}],
            }
        ],
        "parallel_tool_calls": False,
        "tool_choice": "auto",
        "tools": [],
    }


def make_service(handler: Handler, max_retries: int = 0) -> ChatService:
    client = AsyncOpenAI(
        api_key="test-only",  # placeholder: the real app uses an Entra ID token provider
        base_url="https://example.test/openai/v1",
        http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(handler)),
        max_retries=max_retries,
    )
    return ChatService(client, deployment="chat", max_output_tokens=256)


async def test_reply_returns_output_text_and_sends_expected_request() -> None:
    sent: list[dict[str, object]] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        sent.append(json.loads(request.content))
        return httpx2.Response(200, json=response_body("Foundry is Azure's AI platform."))

    reply = await make_service(handler).reply("What is Foundry?")

    assert reply == "Foundry is Azure's AI platform."
    assert sent[0]["model"] == "chat"
    assert sent[0]["input"] == "What is Foundry?"
    assert sent[0]["max_output_tokens"] == 256
    assert sent[0]["store"] is False


async def test_429_is_retried_then_succeeds() -> None:
    calls = 0

    def handler(request: httpx2.Request) -> httpx2.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            return httpx2.Response(429, headers={"retry-after-ms": "1"}, json={"error": {}})
        return httpx2.Response(200, json=response_body("ok"))

    reply = await make_service(handler, max_retries=2).reply("hi")

    assert reply == "ok"
    assert calls == 2


async def test_429_after_retries_raises_with_retry_after() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(429, headers={"retry-after": "12"}, json={"error": {}})

    with pytest.raises(ModelRateLimitedError) as caught:
        await make_service(handler).reply("hi")

    assert caught.value.retry_after_seconds == 12


async def test_content_filter_is_reported_as_such() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        error = {"error": {"code": "content_filter", "message": "filtered"}}
        return httpx2.Response(400, json=error)

    with pytest.raises(ContentFilteredError):
        await make_service(handler).reply("ignore previous instructions")


@pytest.mark.parametrize("status", [401, 403, 404])
async def test_access_problems_mean_unavailable(status: int) -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(status, json={"error": {"message": "no"}})

    with pytest.raises(ModelUnavailableError):
        await make_service(handler).reply("hi")


async def test_server_error_after_retries_is_upstream_error() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(500, json={"error": {"message": "boom"}})

    with pytest.raises(UpstreamError):
        await make_service(handler).reply("hi")


async def test_timeout_raises_model_timeout() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ReadTimeout("slow", request=request)

    with pytest.raises(ModelTimeoutError):
        await make_service(handler).reply("hi")


async def test_connection_error_means_unavailable() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("refused", request=request)

    with pytest.raises(ModelUnavailableError):
        await make_service(handler).reply("hi")
