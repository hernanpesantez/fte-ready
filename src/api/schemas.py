"""Request and response bodies."""

from pydantic import BaseModel, Field

from api.agents.plan_coach import PlanCoachTurn


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000, description="The user's message.")


class ChatResponse(BaseModel):
    reply: str


class HealthResponse(BaseModel):
    status: str


class ReadinessResponse(BaseModel):
    status: str
    deployment: str


class ErrorDetail(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    error: ErrorDetail
    request_id: str


class PlanCoachTurnRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000, description="The engineer's message.")
    conversation_id: str | None = Field(
        default=None,
        max_length=256,
        pattern=r"^conv_[A-Za-z0-9_-]+$",
        description="Leave empty to start a new conversation; send it back to continue one.",
    )


class AgentInfo(BaseModel):
    name: str
    version: str | None = Field(description="The agent version that answered, if reported.")


class PlanCoachTurnResponse(BaseModel):
    conversation_id: str
    agent: AgentInfo
    turn: PlanCoachTurn
