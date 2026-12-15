"""FastAPI dependencies. Tests swap these out with app.dependency_overrides."""

from typing import Annotated, cast

from fastapi import Depends, Request

from api.services.chat import ChatService
from api.services.plan_coach import PlanCoachService
from api.services.readiness import ReadinessService


def get_chat_service(request: Request) -> ChatService:
    return cast(ChatService, request.app.state.chat_service)


def get_plan_coach_service(request: Request) -> PlanCoachService:
    return cast(PlanCoachService, request.app.state.plan_coach_service)


def get_readiness_service(request: Request) -> ReadinessService:
    return cast(ReadinessService, request.app.state.readiness_service)


ChatServiceDep = Annotated[ChatService, Depends(get_chat_service)]
PlanCoachServiceDep = Annotated[PlanCoachService, Depends(get_plan_coach_service)]
ReadinessServiceDep = Annotated[ReadinessService, Depends(get_readiness_service)]
