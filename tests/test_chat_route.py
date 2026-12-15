"""The /chat route: input validation and how service errors become HTTP responses."""

import pytest
from fastapi.testclient import TestClient

from api.services.exceptions import (
    ContentFilteredError,
    ModelError,
    ModelRateLimitedError,
    ModelTimeoutError,
    ModelUnavailableError,
    UpstreamError,
)
from tests.conftest import FakeChatService


def test_chat_returns_the_model_reply(client: TestClient, chat_service: FakeChatService) -> None:
    response = client.post("/chat", json={"message": "What is Foundry?"})

    assert response.status_code == 200
    assert response.json() == {"reply": "Hello from the fake model."}
    assert chat_service.messages == ["What is Foundry?"]


@pytest.mark.parametrize("body", [{}, {"message": ""}, {"message": "x" * 8001}])
def test_chat_rejects_invalid_input(client: TestClient, body: dict[str, str]) -> None:
    assert client.post("/chat", json=body).status_code == 422


@pytest.mark.parametrize(
    ("error", "status", "code"),
    [
        (ContentFilteredError(), 400, "content_filtered"),
        (ModelRateLimitedError(retry_after_seconds=None), 429, "rate_limited"),
        (UpstreamError(), 502, "upstream_error"),
        (ModelUnavailableError(), 503, "model_unavailable"),
        (ModelTimeoutError(), 504, "model_timeout"),
    ],
)
def test_model_errors_map_to_clean_responses(
    client: TestClient, chat_service: FakeChatService, error: ModelError, status: int, code: str
) -> None:
    chat_service.error = error

    response = client.post("/chat", json={"message": "hi"})

    assert response.status_code == status
    body = response.json()
    assert body["error"]["code"] == code
    assert body["request_id"] == response.headers["X-Request-ID"]


def test_rate_limit_passes_retry_after_to_the_caller(
    client: TestClient, chat_service: FakeChatService
) -> None:
    chat_service.error = ModelRateLimitedError(retry_after_seconds=7)

    response = client.post("/chat", json={"message": "hi"})

    assert response.status_code == 429
    assert response.headers["Retry-After"] == "7"


def test_unexpected_errors_hide_details(client: TestClient, chat_service: FakeChatService) -> None:
    chat_service.error = RuntimeError("secret internal detail")

    response = client.post("/chat", json={"message": "hi"})

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    assert "secret" not in response.text
    assert response.headers["X-Request-ID"]


def test_request_id_is_reused_when_valid(client: TestClient) -> None:
    response = client.get("/health", headers={"X-Request-ID": "abc-123"})

    assert response.headers["X-Request-ID"] == "abc-123"


def test_request_id_is_replaced_when_invalid(client: TestClient) -> None:
    response = client.get("/health", headers={"X-Request-ID": "bad id\nwith newline"})

    assert response.headers["X-Request-ID"] != "bad id\nwith newline"
    assert len(response.headers["X-Request-ID"]) == 32
