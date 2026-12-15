"""Shared fixtures. Nothing here talks to Azure: the Foundry services are faked."""

from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.config import Settings
from api.dependencies import get_chat_service, get_readiness_service
from api.main import create_app
from api.services.exceptions import ModelError

ENDPOINT = "https://example.services.ai.azure.com/api/projects/titan-ready"


class FakeChatService:
    """Stands in for ChatService: returns a canned reply or raises a chosen error."""

    def __init__(self) -> None:
        self.reply_text = "Hello from the fake model."
        self.error: Exception | None = None
        self.messages: list[str] = []

    async def reply(self, message: str) -> str:
        self.messages.append(message)
        if self.error:
            raise self.error
        return self.reply_text


class FakeReadinessService:
    def __init__(self) -> None:
        self.deployment = "chat"
        self.error: ModelError | None = None

    async def check(self) -> None:
        if self.error:
            raise self.error


@pytest.fixture
def settings() -> Settings:
    return Settings(foundry_project_endpoint=ENDPOINT, _env_file=None)


@pytest.fixture
def chat_service() -> FakeChatService:
    return FakeChatService()


@pytest.fixture
def readiness_service() -> FakeReadinessService:
    return FakeReadinessService()


@pytest.fixture
def app(
    settings: Settings,
    chat_service: FakeChatService,
    readiness_service: FakeReadinessService,
) -> FastAPI:
    app = create_app(settings)
    app.dependency_overrides[get_chat_service] = lambda: chat_service
    app.dependency_overrides[get_readiness_service] = lambda: readiness_service
    return app


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    # Not used as a context manager, so the lifespan (real Azure clients) never runs.
    yield TestClient(app, raise_server_exceptions=False)
