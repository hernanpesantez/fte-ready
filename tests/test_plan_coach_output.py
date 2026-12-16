"""Reading a Plan coach reply: tidy harmless slips, check the rules, describe failures."""

import json
from typing import Any

import pytest

from api.agents.plan_coach import OnePagePlan
from api.agents.plan_coach_output import (
    FEEDBACK_PREFIX,
    AgentFormatError,
    FormatProblem,
    feedback,
    parse_reply,
    ungrounded_features,
)
from tests.plan_samples import ENGINEER_MESSAGES, plan_turn, question_turn, sample_plan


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


def test_one_feature_is_enough_when_the_engineer_named_one() -> None:
    plan = {**sample_plan(), "features": sample_plan()["features"][:1]}

    parsed = parse_reply(json.dumps({"kind": "plan", "question": None, "plan": plan}))

    assert parsed.turn.plan is not None


def test_feature_count_names_the_field_and_the_counts() -> None:
    plan = {**sample_plan(), "features": sample_plan()["features"] * 2}

    problems = problems_for({"kind": "plan", "question": None, "plan": plan})

    assert [p.as_log() for p in problems] == [
        {"location": "$.plan.features", "rule": "too_long", "max_length": 5, "actual_length": 6}
    ]
    assert "plan.features must have at least 1 and at most 5 items." in feedback(problems)


def make_plan(*said: str) -> OnePagePlan:
    features = [{**sample_plan()["features"][0], "engineer_said": text} for text in said]
    return OnePagePlan.model_validate({**sample_plan(), "features": features})


def test_features_quoted_from_the_engineer_pass() -> None:
    assert ungrounded_features(OnePagePlan.model_validate(sample_plan()), ENGINEER_MESSAGES) == []


@pytest.mark.parametrize(
    "said",
    [
        "Ask IT Questions in   chat",  # case and spacing don't count
        "\u201cturn unanswered questions into tickets.\u201d",  # curly quotes, end punctuation
    ],
)
def test_small_copy_differences_still_pass(said: str) -> None:
    assert ungrounded_features(make_plan(said), ENGINEER_MESSAGES) == []


def test_a_made_up_feature_is_named_by_position() -> None:
    plan = make_plan("ask IT questions in chat", "escalate to IT support", "")

    problems = ungrounded_features(plan, ENGINEER_MESSAGES)

    assert [p.as_log() for p in problems] == [
        {"location": "$.plan.features[1].engineer_said", "rule": "not_from_engineer"},
        {"location": "$.plan.features[2].engineer_said", "rule": "not_from_engineer"},
    ]
    note = feedback(problems)
    assert "Never add a feature of your own" in note
    assert "escalate" not in note  # the note never repeats the reply


def test_the_apps_own_notes_are_not_the_engineers_words() -> None:
    note = feedback([FormatProblem("$.plan.features", "too_long")])
    assert note.startswith(FEEDBACK_PREFIX)

    problems = ungrounded_features(make_plan("plan.features must have"), [note])

    assert [p.rule for p in problems] == ["not_from_engineer"]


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
