"""The /plan-coach/turns route: input validation, response shape and error mapping."""

import pytest
from fastapi.testclient import TestClient

from api.agents.plan_coach import PlanCoachTurn
from api.services.exceptions import (
    AgentOutputError,
    ConversationNotFoundError,
    ModelError,
    ModelUnavailableError,
)
from tests.conftest import FakePlanCoachService
from tests.plan_samples import plan_turn


def test_first_turn_returns_question_and_conversation_id(
    client: TestClient, plan_coach_service: FakePlanCoachService
) -> None:
    response = client.post("/plan-coach/turns", json={"message": "A help desk bot"})

    assert response.status_code == 200
    assert response.json() == {
        "conversation_id": "conv_new",
        "agent": {"name": "plan-coach", "version": "1"},
        "turn": {"kind": "question", "question": "Who will use it?", "plan": None},
    }
    assert plan_coach_service.calls == [("A help desk bot", None)]


def test_follow_up_turn_returns_the_plan(
    client: TestClient, plan_coach_service: FakePlanCoachService
) -> None:
    plan_coach_service.turn = PlanCoachTurn.model_validate(plan_turn())

    response = client.post(
        "/plan-coach/turns", json={"message": "About 200 people", "conversation_id": "conv_1"}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["conversation_id"] == "conv_1"
    assert body["turn"]["kind"] == "plan"
    assert body["turn"]["plan"]["fte_skills"][0]["id"] == "ai-103-genai-agents"


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"message": ""},
        {"message": "x" * 8001},
        {"message": "Hi", "conversation_id": "not-a-conversation"},
        {"message": "Hi", "conversation_id": "conv_" + "a" * 300},
    ],
)
def test_invalid_input_is_rejected(client: TestClient, body: dict[str, str]) -> None:
    assert client.post("/plan-coach/turns", json=body).status_code == 422


@pytest.mark.parametrize(
    ("error", "status", "code"),
    [
        (ConversationNotFoundError(), 404, "conversation_not_found"),
        (AgentOutputError(), 502, "invalid_agent_output"),
        (ModelUnavailableError(), 503, "model_unavailable"),
    ],
)
def test_errors_map_to_clean_responses(
    client: TestClient,
    plan_coach_service: FakePlanCoachService,
    error: ModelError,
    status: int,
    code: str,
) -> None:
    plan_coach_service.error = error

    response = client.post(
        "/plan-coach/turns", json={"message": "Hi"}, headers={"X-Request-ID": "req-123"}
    )

    assert response.status_code == status
    assert response.json() == {
        "error": {"code": code, "message": response.json()["error"]["message"]},
        "request_id": "req-123",
    }
