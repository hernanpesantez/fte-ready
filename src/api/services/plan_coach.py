"""Talk to the Plan coach agent, one turn at a time.

AI-103 (generative AI and agentic solutions): the conversation lives in Foundry. We keep
only its id. Each turn adds the engineer's message to the conversation and asks the agent
for a response, naming the agent with an `agent_reference` (and a version, if pinned).

A plan turn is also checked for grounding: each feature's `engineer_said` must be words
the engineer really wrote. The service reads the engineer's messages back from the
conversation (one extra call, on plan turns only), so a feature the coach made up is
caught here and never reaches the engineer.

When a reply breaks the output format, the log names each broken rule (field path + rule
name, never the text), and the service can ask the coach once more with a note that
names those rules. That retry is set by PLAN_COACH_FORMAT_RETRIES (0 turns it off).
"""

import logging
from collections.abc import Awaitable
from dataclasses import dataclass
from typing import Any

import openai
from openai import AsyncOpenAI

from api.agents.plan_coach import PlanCoachTurn
from api.agents.plan_coach_output import (
    AgentFormatError,
    FormatProblem,
    ParsedReply,
    feedback,
    parse_reply,
    ungrounded_features,
)
from api.services.exceptions import AgentOutputError, ConversationNotFoundError
from api.services.openai_errors import translate_error

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class PlanCoachResult:
    conversation_id: str
    agent_name: str
    agent_version: str | None
    turn: PlanCoachTurn


class PlanCoachService:
    def __init__(
        self,
        client: AsyncOpenAI,
        agent_name: str,
        agent_version: str | None,
        format_retries: int = 1,
    ) -> None:
        self._client = client
        self._agent_name = agent_name
        self._agent_version = agent_version
        self._format_retries = format_retries

    def _agent_reference(self) -> dict[str, str]:
        reference = {"type": "agent_reference", "name": self._agent_name}
        if self._agent_version:
            reference["version"] = self._agent_version
        return reference

    async def take_turn(self, message: str, conversation_id: str | None) -> PlanCoachResult:
        conversation_id = await self._call(self._conversation(conversation_id))
        text_in = message
        for attempt in range(1, self._format_retries + 2):
            response = await self._call(self._respond(conversation_id, text_in))
            name, version = _answered_by(response, self._agent_name)
            context = {
                "conversation_id": conversation_id,
                "response_id": getattr(response, "id", None),
                "agent_version": version,
                "attempt": attempt,
            }

            if response.status != "completed":
                # A 200 can still be "incomplete" (e.g. ran out of tokens) or "failed".
                # Asking again would most likely stop the same way, so no retry here.
                logger.warning(
                    "Agent response not completed", extra={**context, "status": response.status}
                )
                raise AgentOutputError

            problems: list[FormatProblem] = []
            fixes: list[str] = []
            parsed: ParsedReply | None = None
            try:
                parsed = parse_reply(response.output_text)
            except AgentFormatError as exc:
                problems, fixes = exc.problems, exc.fixes
            else:
                fixes = parsed.fixes
                plan = parsed.turn.plan
                if plan is not None:
                    engineer_said = await self._call(self._engineer_messages(conversation_id))
                    problems = ungrounded_features(plan, engineer_said)

            if parsed is not None and not problems:
                if fixes:
                    logger.info("Agent output tidied", extra={**context, "fixes": fixes})
                return PlanCoachResult(conversation_id, name, version, parsed.turn)

            will_retry = attempt <= self._format_retries
            # Field paths and rule names only: the reply may repeat the engineer's text.
            logger.warning(
                "Agent output failed validation",
                extra={
                    **context,
                    "error_count": len(problems),
                    "errors": [problem.as_log() for problem in problems],
                    "fixes": fixes,
                    "will_retry": will_retry,
                },
            )
            if not will_retry:
                raise AgentOutputError
            # The note goes into the conversation, like any message. It holds only
            # fixed text about the rules, never anything from the reply.
            text_in = feedback(problems)

        raise AssertionError("unreachable: the loop returns or raises")  # pragma: no cover

    async def _respond(self, conversation_id: str, text_in: str) -> Any:
        return await self._client.responses.create(
            conversation=conversation_id,
            input=text_in,
            extra_body={"agent_reference": self._agent_reference()},
        )

    async def _call[T](self, call: Awaitable[T]) -> T:
        """Await one Foundry call and turn its errors into the app's errors."""
        try:
            return await call
        except openai.NotFoundError as exc:
            # 404 here means the agent (or the pinned version) does not exist yet.
            logger.error(
                "Plan coach agent not found. Run: python -m api.agents.cli create-version",
                extra={"agent": self._agent_name, "version": self._agent_version},
            )
            raise translate_error(exc) or exc from exc
        except ConversationNotFoundError:
            raise
        except Exception as exc:
            error = translate_error(exc)
            if error is None:
                raise
            raise error from exc

    async def _engineer_messages(self, conversation_id: str) -> list[str]:
        """The text of every user message in the conversation, oldest first."""
        texts: list[str] = []
        async for item in self._client.conversations.items.list(
            conversation_id, limit=100, order="asc"
        ):
            if getattr(item, "type", None) != "message" or getattr(item, "role", None) != "user":
                continue
            for part in getattr(item, "content", None) or []:
                text = getattr(part, "text", None)
                if isinstance(text, str):
                    texts.append(text)
        return texts

    async def _conversation(self, conversation_id: str | None) -> str:
        if conversation_id is None:
            return (await self._client.conversations.create()).id
        try:
            await self._client.conversations.retrieve(conversation_id)
        except openai.NotFoundError as exc:
            raise ConversationNotFoundError from exc
        return conversation_id


def _answered_by(response: Any, default_name: str) -> tuple[str, str | None]:
    """Read which agent version answered. Foundry adds `agent_reference` to the response."""
    reference = getattr(response, "agent_reference", None)
    if isinstance(reference, dict):
        version = reference.get("version")
        return str(reference.get("name") or default_name), str(version) if version else None
    return default_name, None
