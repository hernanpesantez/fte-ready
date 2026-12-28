"""Read one Plan coach reply: tidy harmless slips, check it, and describe what failed.

Structured output should make the reply match the schema, but Learn says structured
outputs aren't supported with Foundry Agent Service, so the app can't count on it. This
module is the safety net:

1. Tidy: slips that leave the meaning clear are fixed, and each fix is recorded by name.
   Examples: a code fence around the JSON, a missing `plan` key on a question turn, a
   draft plan sent along with a question (the question wins, because kind says so).
2. Check: the reply must then pass the Pydantic models in `plan_coach.py`.
3. Ground: on a plan turn, each feature's `engineer_said` must appear in what the
   engineer really wrote (`ungrounded_features`). The service reads those messages from
   the Foundry conversation. A feature the coach made up fails here.
4. Describe: when it fails, each problem is reduced to where it is (a field path) and
   which rule it broke (a rule name, plus counts). Never the model's text: a reply can
   repeat what the engineer typed, and logs are not the place for it.
"""

import json
import re
from dataclasses import dataclass, field
from typing import Any

from pydantic import ValidationError

from api.agents.plan_coach import OnePagePlan, PlanCoachTurn

# Field names that may appear in a log line. Anything else in an error location (for
# example, a key the model made up) is replaced with "?".
_KNOWN_FIELDS = frozenset(
    {
        "kind",
        "question",
        "plan",
        "problem",
        "users",
        "features",
        "engineer_said",
        "story",
        "done_when",
        "constraints",
        "data",
        "region",
        "budget",
        "azure_services",
        "name",
        "why",
        "fte_skills",
        "id",
        "open_questions",
    }
)
# Numbers from Pydantic's error context that help and can't carry text.
_SAFE_CONTEXT = ("min_length", "max_length", "actual_length")

# Every format note the app sends starts with this, so the grounding check can tell the
# app's notes apart from the engineer's own messages in the conversation.
FEEDBACK_PREFIX = "Format check from the FTE Ready app (not from the engineer):"

_CODE_FENCE = re.compile(r"^```[A-Za-z]*\s*\n?(?P<body>.*?)\n?\s*```$", re.DOTALL)
# For the grounding check: what may sit around a quote, and curly quotes made straight.
_QUOTE_EDGES = " .,;:!?\"'()[]-"
_TYPOGRAPHIC = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"'})


@dataclass(frozen=True)
class FormatProblem:
    """One broken rule: where (a field path, "$" for the whole reply) and which rule."""

    location: str
    rule: str
    counts: dict[str, int] = field(default_factory=dict)

    def as_log(self) -> dict[str, Any]:
        return {"location": self.location, "rule": self.rule, **self.counts}


class AgentFormatError(Exception):
    """The reply could not be read as a valid turn, even after tidying."""

    def __init__(self, problems: list[FormatProblem], fixes: list[str]) -> None:
        super().__init__(f"{len(problems)} format problem(s)")
        self.problems = problems
        self.fixes = fixes


@dataclass(frozen=True)
class ParsedReply:
    turn: PlanCoachTurn
    fixes: list[str]  # names of the slips that were tidied, empty if none


def parse_reply(text: str) -> ParsedReply:
    """Tidy, then check, one reply. Raises AgentFormatError with the problems found."""
    fixes: list[str] = []
    stripped = text.strip()
    fenced = _CODE_FENCE.match(stripped)
    if fenced:
        stripped = fenced.group("body").strip()
        fixes.append("removed_code_fence")

    try:
        data = json.loads(stripped)
    except json.JSONDecodeError:
        raise AgentFormatError([FormatProblem("$", "json_invalid")], fixes) from None
    if not isinstance(data, dict):
        raise AgentFormatError([FormatProblem("$", "not_an_object")], fixes)

    fixes.extend(_tidy(data))
    try:
        turn = PlanCoachTurn.model_validate(data)
    except ValidationError as exc:
        raise AgentFormatError(describe(exc), fixes) from None
    return ParsedReply(turn, fixes)


def _tidy(data: dict[str, Any]) -> list[str]:
    """Fix slips in place when `kind` leaves no doubt about what the coach meant."""
    fixes: list[str] = []
    kind = data.get("kind")
    if kind == "question":
        if data.get("plan") is not None:
            fixes.append("dropped_plan_from_question_turn")
        elif "plan" not in data:
            fixes.append("added_missing_plan_null")
        data["plan"] = None
    elif kind == "plan":
        if data.get("question") is not None:
            fixes.append("dropped_question_from_plan_turn")
        elif "question" not in data:
            fixes.append("added_missing_question_null")
        data["question"] = None
    return fixes


def ungrounded_features(plan: OnePagePlan, engineer_messages: list[str]) -> list[FormatProblem]:
    """Features whose `engineer_said` is not in anything the engineer wrote.

    Case, spacing, curly quotes and punctuation at the ends of the quote don't count, so a
    faithful copy passes. A paraphrase, or a feature the coach made up, does not. The
    app's own format notes are not the engineer's words, so they are left out.
    """
    said = "\n".join(
        _normalize(text) for text in engineer_messages if not text.startswith(FEEDBACK_PREFIX)
    )
    problems = []
    for index, feature in enumerate(plan.features):
        quote = _normalize(feature.engineer_said).strip(_QUOTE_EDGES)
        if not quote or quote not in said:
            problems.append(
                FormatProblem(f"$.plan.features[{index}].engineer_said", "not_from_engineer")
            )
    return problems


def _normalize(text: str) -> str:
    return " ".join(text.translate(_TYPOGRAPHIC).lower().split())


def describe(exc: ValidationError) -> list[FormatProblem]:
    """Each Pydantic error as a field path and a rule name, with no input values."""
    problems = []
    for error in exc.errors(include_url=False, include_input=False, include_context=True):
        context = error.get("ctx") or {}
        counts = {
            key: context[key]
            for key in _SAFE_CONTEXT
            if isinstance(context.get(key), int) and not isinstance(context.get(key), bool)
        }
        problems.append(FormatProblem(_location(error["loc"]), error["type"], counts))
    return problems


def _location(loc: tuple[int | str, ...]) -> str:
    path = "$"
    for part in loc:
        if isinstance(part, int):
            path += f"[{part}]"
        else:
            path += "." + (part if part in _KNOWN_FIELDS else "?")
    return path


def feedback(problems: list[FormatProblem]) -> str:
    """A note for the coach naming the rules it broke. Built only from fixed text."""
    lines = sorted({_rule_text(problem) for problem in problems})
    return (
        f"{FEEDBACK_PREFIX} your last answer "
        "was rejected. Fix these and answer the engineer's last message again, following "
        "every output rule:\n" + "\n".join(f"- {line}" for line in lines)
    )


def _rule_text(problem: FormatProblem) -> str:
    where, rule = problem.location, problem.rule
    if rule in ("json_invalid", "not_an_object"):
        return "Answer with one JSON object only: no code fences, no text around it."
    if rule == "question_turn_without_question":
        return 'When kind is "question", question must be one non-empty question.'
    if rule == "plan_turn_without_plan":
        return 'When kind is "plan", plan must be the full plan.'
    if where == "$.plan.features" and rule in ("too_short", "too_long"):
        return "plan.features must have at least 1 and at most 5 items."
    if rule == "not_from_engineer":
        return (
            "Every feature must be one the engineer named, with their exact words in "
            "engineer_said. Never add a feature of your own. If the engineer hasn't told "
            'you the features yet, ask them (kind "question") instead of returning a plan.'
        )
    if where in ("$.plan.azure_services", "$.plan.fte_skills") and rule == "too_short":
        return f"{where[2:]} must have at least 1 item."
    if rule == "literal_error" and where.endswith(".id"):
        return "fte_skills ids must come from the list in your instructions."
    if rule == "missing":
        return f"{where[2:] or 'The answer'} is missing: include every key in the schema."
    return f"{where[2:] or 'The answer'} broke the rule '{rule}'."
