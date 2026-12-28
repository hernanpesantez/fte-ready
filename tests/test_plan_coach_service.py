"""PlanCoachService against a real AsyncOpenAI client whose HTTP calls are answered locally."""

import json
import logging
from collections.abc import Callable
from typing import Any

import httpx2
import pytest
from openai import AsyncOpenAI

from api.logging_config import JsonFormatter
from api.services.exceptions import (
    AgentOutputError,
    ConversationNotFoundError,
    ModelRateLimitedError,
    ModelUnavailableError,
)
from api.services.plan_coach import PlanCoachService
from tests.plan_samples import ENGINEER_MESSAGES, plan_turn, question_turn, sample_plan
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


def make_service(
    handler: Handler, version: str | None = None, retries: int = 1
) -> PlanCoachService:
    client = AsyncOpenAI(
        api_key="test-only",  # placeholder: the real app uses an Entra ID token provider
        base_url="https://example.test/openai/v1",
        http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(handler)),
        max_retries=0,
    )
    return PlanCoachService(
        client, agent_name="plan-coach", agent_version=version, format_retries=retries
    )


def items_page(user_texts: list[str]) -> dict[str, Any]:
    """The conversation's items as Foundry lists them: the engineer's messages and a reply."""
    items: list[dict[str, Any]] = [
        {
            "type": "message",
            "id": f"msg_{index}",
            "role": "user",
            "status": "completed",
            "content": [{"type": "input_text", "text": text}],
        }
        for index, text in enumerate(user_texts)
    ]
    items.append(
        {
            "type": "message",
            "id": "msg_reply",
            "role": "assistant",
            "status": "completed",
            # The coach's own words never count as the engineer's.
            "content": [{"type": "output_text", "text": "escalate to IT support"}],
        }
    )
    return {
        "object": "list",
        "data": items,
        "first_id": "msg_0",
        "last_id": "msg_reply",
        "has_more": False,
    }


class Recorder:
    """Answers each call and remembers what was sent."""

    def __init__(
        self,
        answer: dict[str, Any],
        conversation_status: int = 200,
        engineer_messages: list[str] | None = None,
    ) -> None:
        self.answer = answer
        self.conversation_status = conversation_status
        self.engineer_messages = (
            ENGINEER_MESSAGES if engineer_messages is None else engineer_messages
        )
        self.calls: list[tuple[str, str, dict[str, Any] | None]] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content) if request.content else None
        self.calls.append((request.method, request.url.path, body))
        if request.url.path.endswith("/items"):
            return httpx2.Response(200, json=items_page(self.engineer_messages))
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
        # A plan turn reads the engineer's messages back to check the features.
        "/openai/v1/conversations/conv_existing/items",
    ]


async def test_question_turns_skip_the_grounding_check() -> None:
    recorder = Recorder(agent_response(json.dumps(question_turn())))

    await make_service(recorder).take_turn("A help desk bot", None)

    assert not any(path.endswith("/items") for _, path, _ in recorder.calls)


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


class Sequence(Recorder):
    """Gives the agent's answers in order, one per responses call."""

    def __init__(self, answers: list[dict[str, Any]]) -> None:
        super().__init__(answers[0])
        self.answers = list(answers)

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        if request.url.path.endswith("/responses") and self.answers:
            self.answer = self.answers.pop(0)
        return super().__call__(request)

    def responses_inputs(self) -> list[Any]:
        return [
            body["input"] for _, path, body in self.calls if path.endswith("/responses") and body
        ]


def too_many_features(engineer_text: str = "SECRET-TEXT") -> dict[str, Any]:
    plan = sample_plan()
    plan["problem"] = engineer_text  # stands in for text the engineer typed
    plan["features"] = plan["features"] * 2
    return agent_response(json.dumps({"kind": "plan", "question": None, "plan": plan}))


def warnings_from(caplog: pytest.LogCaptureFixture) -> list[logging.LogRecord]:
    return [r for r in caplog.records if r.message == "Agent output failed validation"]


async def test_format_failure_is_retried_once_with_the_broken_rule(
    caplog: pytest.LogCaptureFixture,
) -> None:
    recorder = Sequence([too_many_features(), agent_response(json.dumps(plan_turn()))])

    with caplog.at_level(logging.INFO):
        result = await make_service(recorder, retries=1).take_turn("Done", "conv_existing")

    assert result.turn.plan is not None
    first, retry = recorder.responses_inputs()
    assert first == "Done"
    assert "plan.features must have at least 1 and at most 5 items." in retry
    assert "SECRET" not in retry
    [warning] = warnings_from(caplog)
    assert warning.errors == [  # type: ignore[attr-defined]
        {"location": "$.plan.features", "rule": "too_long", "max_length": 5, "actual_length": 6}
    ]
    assert warning.will_retry is True  # type: ignore[attr-defined]
    assert warning.attempt == 1  # type: ignore[attr-defined]


async def test_no_retry_when_turned_off() -> None:
    recorder = Sequence([too_many_features(), agent_response(json.dumps(plan_turn()))])

    with pytest.raises(AgentOutputError):
        await make_service(recorder, retries=0).take_turn("Done", "conv_existing")

    assert len(recorder.responses_inputs()) == 1


async def test_gives_up_after_the_retry(caplog: pytest.LogCaptureFixture) -> None:
    recorder = Sequence([too_many_features(), too_many_features()])

    with pytest.raises(AgentOutputError):
        await make_service(recorder, retries=1).take_turn("Done", "conv_existing")

    assert len(recorder.responses_inputs()) == 2
    assert [r.will_retry for r in warnings_from(caplog)] == [True, False]  # type: ignore[attr-defined]


async def test_log_line_never_holds_the_reply_text(caplog: pytest.LogCaptureFixture) -> None:
    recorder = Sequence([too_many_features(), too_many_features()])

    with pytest.raises(AgentOutputError):
        await make_service(recorder, retries=1).take_turn("Done", "conv_existing")

    formatter = JsonFormatter()
    for record in caplog.records:
        assert "SECRET" not in formatter.format(record)


async def test_incomplete_reply_is_not_retried() -> None:
    recorder = Sequence([agent_response(json.dumps(question_turn()), status="incomplete")])

    with pytest.raises(AgentOutputError):
        await make_service(recorder, retries=1).take_turn("Hi", None)

    assert len(recorder.responses_inputs()) == 1


async def test_tidied_reply_is_used_and_logged(caplog: pytest.LogCaptureFixture) -> None:
    draft = {**question_turn(), "plan": sample_plan()}
    recorder = Sequence([agent_response(json.dumps(draft))])

    with caplog.at_level(logging.INFO):
        result = await make_service(recorder).take_turn("Hi", None)

    assert result.turn.kind == "question"
    assert result.turn.plan is None
    [tidied] = [r for r in caplog.records if r.message == "Agent output tidied"]
    assert tidied.fixes == ["dropped_plan_from_question_turn"]  # type: ignore[attr-defined]


def made_up_feature() -> dict[str, Any]:
    plan = sample_plan()
    plan["features"][1]["engineer_said"] = "escalate to IT support"
    return agent_response(json.dumps({"kind": "plan", "question": None, "plan": plan}))


async def test_a_made_up_feature_sends_the_coach_back_to_ask(
    caplog: pytest.LogCaptureFixture,
) -> None:
    # Version 2's slip: a plan after one answer, with a feature nobody asked for.
    features_question = question_turn("What should the assistant do for employees?")
    recorder = Sequence([made_up_feature(), agent_response(json.dumps(features_question))])

    result = await make_service(recorder, retries=1).take_turn("About 200", "conv_existing")

    assert result.turn.kind == "question"
    _, retry = recorder.responses_inputs()
    assert 'ask them (kind "question") instead of returning a plan' in retry
    [warning] = warnings_from(caplog)
    assert warning.errors == [  # type: ignore[attr-defined]
        {"location": "$.plan.features[1].engineer_said", "rule": "not_from_engineer"}
    ]


async def test_made_up_features_after_the_retry_are_rejected() -> None:
    recorder = Sequence([made_up_feature(), made_up_feature()])

    with pytest.raises(AgentOutputError):
        await make_service(recorder, retries=1).take_turn("About 200", "conv_existing")

    items_calls = [call for call in recorder.calls if call[1].endswith("/items")]
    assert len(items_calls) == 2
