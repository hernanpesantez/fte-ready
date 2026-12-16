"""Reading a Plan coach reply: tidy harmless slips, check the rules, describe failures."""

import json
from typing import Any

import pytest

from api.agents.plan_coach_output import AgentFormatError, FormatProblem, feedback, parse_reply
from tests.plan_samples import plan_turn, question_turn, sample_plan


def problems_for(reply: Any) -> list[FormatProblem]:
    text = reply if isinstance(reply, str) else json.dumps(reply)
    with pytest.raises(AgentFormatError) as caught:
        parse_reply(text)
    return caught.value.problems


def test_valid_replies_need_no_fixes() -> None:
    assert parse_reply(json.dumps(question_turn())).fixes == []
    parsed = parse_reply(json.dumps(plan_turn()))
    assert parsed.turn.plan is not None
    assert parsed.fixes == []


@pytest.mark.parametrize(
    ("reply", "fix"),
    [
        ("```json\n" + json.dumps(question_turn()) + "\n```", "removed_code_fence"),
        ({**question_turn(), "plan": sample_plan()}, "dropped_plan_from_question_turn"),
        ({"kind": "question", "question": "Who?"}, "added_missing_plan_null"),
        ({**plan_turn(), "question": "Anything else?"}, "dropped_question_from_plan_turn"),
        ({"kind": "plan", "plan": sample_plan()}, "added_missing_question_null"),
    ],
)
def test_harmless_slips_are_tidied_and_named(reply: Any, fix: str) -> None:
    text = reply if isinstance(reply, str) else json.dumps(reply)

    parsed = parse_reply(text)

    assert parsed.fixes == [fix]
    if parsed.turn.kind == "question":
        assert parsed.turn.plan is None
    else:
        assert parsed.turn.question is None


def test_feature_count_names_the_field_and_the_counts() -> None:
    plan = {**sample_plan(), "features": sample_plan()["features"][:2]}

    problems = problems_for({"kind": "plan", "question": None, "plan": plan})

    assert [p.as_log() for p in problems] == [
        {"location": "$.plan.features", "rule": "too_short", "min_length": 3, "actual_length": 2}
    ]
    assert "plan.features must have at least 3 and at most 5 items." in feedback(problems)


@pytest.mark.parametrize(
    ("reply", "location", "rule"),
    [
        ("not json", "$", "json_invalid"),
        ("[1, 2]", "$", "not_an_object"),
        (
            {"kind": "question", "question": "  ", "plan": None},
            "$",
            "question_turn_without_question",
        ),
        ({"kind": "plan", "question": None, "plan": None}, "$", "plan_turn_without_plan"),
        (
            {"kind": "plan", "question": None, "plan": {**sample_plan(), "azure_services": []}},
            "$.plan.azure_services",
            "too_short",
        ),
        (
            {
                "kind": "plan",
                "question": None,
                "plan": {k: v for k, v in sample_plan().items() if k != "users"},
            },
            "$.plan.users",
            "missing",
        ),
    ],
)
def test_each_rule_is_named(reply: Any, location: str, rule: str) -> None:
    problems = problems_for(reply)

    assert (problems[0].location, problems[0].rule) == (location, rule)


def test_problems_never_carry_the_reply_text() -> None:
    plan = sample_plan()
    plan["fte_skills"] = [{"id": "SECRET-ID", "why": "SECRET-WHY"}]
    reply = {"kind": "plan", "question": None, "plan": plan, "SECRET-KEY": "SECRET-VALUE"}

    problems = problems_for(reply)

    logged = json.dumps([p.as_log() for p in problems]) + feedback(problems)
    assert "SECRET" not in logged
    assert {p.location for p in problems} == {"$.?", "$.plan.fte_skills[0].id"}
