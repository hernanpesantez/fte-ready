"""Talk to the Plan coach agent, one turn at a time.

AI-103 (generative AI and agentic solutions): the conversation lives in Foundry. We keep
only its id. Each turn adds the engineer's message to the conversation and asks the agent
for a response, naming the agent with an `agent_reference` (and a version, if pinned).
"""

import logging
from dataclasses import dataclass
from typing import Any

import openai
from openai import AsyncOpenAI
from pydantic import ValidationError

from api.agents.plan_coach import PlanCoachTurn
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
    def __init__(self, client: AsyncOpenAI, agent_name: str, agent_version: str | None) -> None:
        self._client = client
        self._agent_name = agent_name
        self._agent_version = agent_version

    def _agent_reference(self) -> dict[str, str]:
        reference = {"type": "agent_reference", "name": self._agent_name}
        if self._agent_version:
            reference["version"] = self._agent_version
        return reference

    async def take_turn(self, message: str, conversation_id: str | None) -> PlanCoachResult:
        try:
            conversation_id = await self._conversation(conversation_id)
            response = await self._client.responses.create(
                conversation=conversation_id,
                input=message,
                extra_body={"agent_reference": self._agent_reference()},
            )
        except openai.NotFoundError as exc:
            # 404 here means the agent (or the pinned version) does not exist yet.
            logger.error(
                "Plan coach agent not found. Run: python -m api.agents.cli create-version",
                extra={"agent": self._agent_name, "version": self._agent_version},
            )
            raise translate_error(exc) or exc from exc
        except (ConversationNotFoundError, AgentOutputError):
            raise
        except Exception as exc:
            error = translate_error(exc)
            if error is None:
                raise
            raise error from exc

        if response.status != "completed":
            # A 200 can still be "incomplete" (e.g. ran out of tokens) or "failed".
            logger.warning("Agent response not completed", extra={"status": response.status})
            raise AgentOutputError

        try:
            turn = PlanCoachTurn.model_validate_json(response.output_text)
        except ValidationError as exc:
            # Log only the error count: the reply may contain the engineer's own text.
            logger.warning("Agent output failed validation", extra={"errors": exc.error_count()})
            raise AgentOutputError from exc

        name, version = _answered_by(response, self._agent_name)
        return PlanCoachResult(conversation_id, name, version, turn)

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
