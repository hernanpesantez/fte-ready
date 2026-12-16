"""PlanCoachService against a real AsyncOpenAI client whose HTTP calls are answered locally."""

import json
from collections.abc import Callable
from typing import Any

import httpx2
import pytest
from openai import AsyncOpenAI

from api.services.exceptions import (
    AgentOutputError,
    ConversationNotFoundError,
    ModelRateLimitedError,
    ModelUnavailableError,
)
from api.services.plan_coach import PlanCoachService
from tests.plan_samples import plan_turn, question_turn
from tests.test_chat_service import response_body

Handler = Callable[[httpx2.Request], httpx2.Response]


def agent_response(text: str, status: str = "completed", version: str = "3") -> dict[str, Any]:
    body = response_body(text)
    body["status"] = status
    body["agent_reference"] = {"type": "agent_reference", "name": "plan-coach", "version": version}
    return body


def conversation(conv_id: str = "conv_abc") -> dict[str, Any]:
    return {"id": conv_id, "object": "conversation", "created_at": 0, "metadata": {}}


def not_found() -> httpx2.Response:
    return httpx2.Response(404, json={"error": {"message": "not found", "code": "not_found"}})


def make_service(handler: Handler, version: str | None = None) -> PlanCoachService:
    client = AsyncOpenAI(
        api_key="test-only",  # placeholder: the real app uses an Entra ID token provider
        base_url="https://example.test/openai/v1",
        http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(handler)),
        max_retries=0,
    )
    return PlanCoachService(client, agent_name="plan-coach", agent_version=version)


class Recorder:
    """Answers each call and remembers what was sent."""

    def __init__(self, answer: dict[str, Any], conversation_status: int = 200) -> None:
        self.answer = answer
        self.conversation_status = conversation_status
        self.calls: list[tuple[str, str, dict[str, Any] | None]] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content) if request.content else None
        self.calls.append((request.method, request.url.path, body))
        if request.url.path.endswith("/conversations"):
            return httpx2.Response(200, json=conversation())
        if "/conversations/" in request.url.path:
            if self.conversation_status == 404:
                return not_found()
            return httpx2.Response(200, json=conversation("conv_existing"))
        return httpx2.Response(200, json=self.answer)


async def test_first_turn_creates_a_conversation_and_names_the_agent() -> None:
    recorder = Recorder(agent_response(json.dumps(question_turn())))

    result = await make_service(recorder).take_turn("A help desk bot", None)

    assert result.conversation_id == "conv_abc"
    assert result.turn.kind == "question"
    assert (result.agent_name, result.agent_version) == ("plan-coach", "3")
    method, path, body = recorder.calls[-1]
    assert (method, path) == ("POST", "/openai/v1/responses")
    assert body is not None
    assert body["conversation"] == "conv_abc"
    assert body["input"] == "A help desk bot"
    assert body["agent_reference"] == {"type": "agent_reference", "name": "plan-coach"}
    assert "model" not in body  # the agent definition decides the model


async def test_follow_up_turn_reuses_the_conversation_and_returns_the_plan() -> None:
    recorder = Recorder(agent_response(json.dumps(plan_turn())))

    result = await make_service(recorder).take_turn("200 employees", "conv_existing")

    assert result.conversation_id == "conv_existing"
    assert result.turn.plan is not None
    assert [call[1] for call in recorder.calls] == [
        "/openai/v1/conversations/conv_existing",
        "/openai/v1/responses",
    ]


async def test_pinned_version_is_sent() -> None:
    recorder = Recorder(agent_response(json.dumps(question_turn()), version="2"))

    result = await make_service(recorder, version="2").take_turn("Idea", None)

    body = recorder.calls[-1][2]
    assert body is not None
    assert body["agent_reference"]["version"] == "2"
    assert result.agent_version == "2"


async def test_unknown_conversation_is_reported() -> None:
    recorder = Recorder(agent_response("{}"), conversation_status=404)

    with pytest.raises(ConversationNotFoundError):
        await make_service(recorder).take_turn("Hi", "conv_gone")


@pytest.mark.parametrize(
    "answer",
    [
        agent_response("not json"),
        agent_response(json.dumps({"kind": "plan", "question": None, "plan": None})),
        agent_response(json.dumps(question_turn()), status="incomplete"),
    ],
)
async def test_bad_agent_output_is_rejected(answer: dict[str, Any]) -> None:
    with pytest.raises(AgentOutputError):
        await make_service(Recorder(answer)).take_turn("Hi", None)


async def test_missing_agent_means_unavailable() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.url.path.endswith("/conversations"):
            return httpx2.Response(200, json=conversation())
        return not_found()

    with pytest.raises(ModelUnavailableError):
        await make_service(handler).take_turn("Hi", None)


async def test_rate_limit_is_translated() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.url.path.endswith("/conversations"):
            return httpx2.Response(200, json=conversation())
        return httpx2.Response(429, headers={"retry-after": "7"}, json={"error": {}})

    with pytest.raises(ModelRateLimitedError) as caught:
        await make_service(handler).take_turn("Hi", None)
    assert caught.value.retry_after_seconds == 7
