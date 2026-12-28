"""The Plan coach definition: output schema rules, FTE catalog and turn validation."""

import json
from typing import Any

import pytest
from pydantic import ValidationError

from api.agents.fte_skills import FTE_SKILL_IDS, FTE_SKILLS
from api.agents.plan_coach import (
    INSTRUCTIONS,
    PlanCoachTurn,
    build_definition,
    check_catalog_matches,
    output_schema,
)
from tests.plan_samples import plan_turn, question_turn, sample_plan

UNSUPPORTED = {"minItems", "maxItems", "minLength", "maxLength", "pattern", "format", "default"}


def _objects(node: Any) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    if isinstance(node, dict):
        if node.get("type") == "object":
            found.append(node)
        for value in node.values():
            found.extend(_objects(value))
    elif isinstance(node, list):
        for item in node:
            found.extend(_objects(item))
    return found


def _keys(node: Any) -> set[str]:
    if isinstance(node, dict):
        keys = set(node)
        for name, value in node.items():
            if name in ("properties", "$defs"):
                keys -= {name}
                keys |= {"properties"}
                for sub in value.values():
                    keys |= _keys(sub)
            else:
                keys |= _keys(value)
        return keys
    if isinstance(node, list):
        return set().union(*(_keys(item) for item in node)) if node else set()
    return set()


def test_schema_follows_strict_mode_rules() -> None:
    schema = output_schema()
    objects = _objects(schema)

    assert objects, "expected object types in the schema"
    for obj in objects:
        assert obj["additionalProperties"] is False
        assert obj["required"] == list(obj["properties"])
    assert not _keys(schema) & UNSUPPORTED
    assert "anyOf" not in schema  # the root must be a plain object


def test_schema_lists_exactly_the_catalog_ids() -> None:
    check_catalog_matches()
    enum = output_schema()["$defs"]["FteSkillPick"]["properties"]["id"]["enum"]
    assert enum == list(FTE_SKILL_IDS)
    assert len(set(FTE_SKILL_IDS)) == len(FTE_SKILLS)


def test_instructions_list_every_catalog_id() -> None:
    for skill_id in FTE_SKILL_IDS:
        assert f"- {skill_id}:" in INSTRUCTIONS


def test_definition_is_a_prompt_agent_with_strict_json_output() -> None:
    definition = build_definition("chat").as_dict()

    assert definition["kind"] == "prompt"
    assert definition["model"] == "chat"
    output_format = definition["text"]["format"]
    assert output_format["type"] == "json_schema"
    assert output_format["strict"] is True
    assert output_format["schema"] == output_schema()


def test_valid_turns_parse() -> None:
    assert PlanCoachTurn.model_validate(question_turn()).kind == "question"
    turn = PlanCoachTurn.model_validate_json(json.dumps(plan_turn()))
    assert turn.plan is not None
    assert len(turn.plan.features) == 3


@pytest.mark.parametrize(
    "turn",
    [
        {"kind": "question", "question": None, "plan": None},
        {"kind": "question", "question": "Who?", "plan": sample_plan()},
        {"kind": "plan", "question": None, "plan": None},
        {"kind": "plan", "question": None, "plan": {**sample_plan(), "features": []}},
        {
            "kind": "plan",
            "question": None,
            "plan": {**sample_plan(), "fte_skills": [{"id": "made-up", "why": "x"}]},
        },
        {**question_turn(), "extra": "not allowed"},
    ],
)
def test_invalid_turns_are_rejected(turn: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        PlanCoachTurn.model_validate(turn)


def test_instructions_state_the_rules_the_schema_cannot() -> None:
    assert "at least 1 and at most 5 items" in INSTRUCTIONS
    assert "plan.azure_services and plan.fte_skills each have at least 1 item" in INSTRUCTIONS
    assert "Never send a draft plan with a question" in INSTRUCTIONS
    schema = output_schema()
    features = schema["$defs"]["OnePagePlan"]["properties"]["features"]
    assert "at least 1, at most 5" in features["description"]
    story = schema["$defs"]["UserStory"]
    assert story["required"] == ["engineer_said", "story", "done_when"]


def test_instructions_ask_about_features_and_never_invent_them() -> None:
    assert "Never return a plan before the engineer has answered your question about " in (
        INSTRUCTIONS
    )
    assert "Never add a feature of your own" in INSTRUCTIONS
    assert "likely ones" not in INSTRUCTIONS  # version 2 told the coach to invent features
    assert "Azure AI Search" in INSTRUCTIONS
