from fastapi import APIRouter

from api.dependencies import PlanCoachServiceDep
from api.schemas import AgentInfo, ErrorResponse, PlanCoachTurnRequest, PlanCoachTurnResponse

router = APIRouter(prefix="/plan-coach", tags=["plan coach"])


@router.post(
    "/turns",
    response_model=PlanCoachTurnResponse,
    responses={
        400: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
        504: {"model": ErrorResponse},
    },
)
async def take_turn(
    body: PlanCoachTurnRequest, service: PlanCoachServiceDep
) -> PlanCoachTurnResponse:
    """Send one message to the Plan coach. It answers with a question or the finished plan.

    Leave `conversation_id` empty the first time, then send back the one you got.
    """
    result = await service.take_turn(body.message, body.conversation_id)
    return PlanCoachTurnResponse(
        conversation_id=result.conversation_id,
        agent=AgentInfo(name=result.agent_name, version=result.agent_version),
        turn=result.turn,
    )
