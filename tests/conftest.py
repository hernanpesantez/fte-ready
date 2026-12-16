"""Shared fixtures. Nothing here talks to Azure: the Foundry services are faked."""

from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.agents.plan_coach import PlanCoachTurn
from api.config import Settings
from api.dependencies import get_chat_service, get_plan_coach_service, get_readiness_service
from api.main import create_app
from api.services.exceptions import ModelError
from api.services.plan_coach import PlanCoachResult

ENDPOINT = "https://example.services.ai.azure.com/api/projects/fte-ready"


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


class FakePlanCoachService:
    """Stands in for PlanCoachService: returns a canned turn or raises a chosen error."""

    def __init__(self) -> None:
        self.turn = PlanCoachTurn(kind="question", question="Who will use it?", plan=None)
        self.error: Exception | None = None
        self.calls: list[tuple[str, str | None]] = []

    async def take_turn(self, message: str, conversation_id: str | None) -> PlanCoachResult:
        self.calls.append((message, conversation_id))
        if self.error:
            raise self.error
        return PlanCoachResult(conversation_id or "conv_new", "plan-coach", "1", self.turn)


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
def plan_coach_service() -> FakePlanCoachService:
    return FakePlanCoachService()


@pytest.fixture
def readiness_service() -> FakeReadinessService:
    return FakeReadinessService()


@pytest.fixture
def app(
    settings: Settings,
    chat_service: FakeChatService,
    readiness_service: FakeReadinessService,
    plan_coach_service: FakePlanCoachService,
) -> FastAPI:
    app = create_app(settings)
    app.dependency_overrides[get_chat_service] = lambda: chat_service
    app.dependency_overrides[get_readiness_service] = lambda: readiness_service
    app.dependency_overrides[get_plan_coach_service] = lambda: plan_coach_service
    return app


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    # Not used as a context manager, so the lifespan (real Azure clients) never runs.
    yield TestClient(app, raise_server_exceptions=False)
