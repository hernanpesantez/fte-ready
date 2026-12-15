from fastapi import APIRouter

from api.dependencies import ReadinessServiceDep
from api.schemas import ErrorResponse, HealthResponse, ReadinessResponse

router = APIRouter(prefix="/health", tags=["health"])


@router.get("", response_model=HealthResponse)
async def liveness() -> HealthResponse:
    """Is the process up? Cheap; calls nothing else."""
    return HealthResponse(status="ok")


@router.get(
    "/ready",
    response_model=ReadinessResponse,
    responses={503: {"model": ErrorResponse}},
)
async def readiness(service: ReadinessServiceDep) -> ReadinessResponse:
    """Can the app serve traffic? Checks the model deployment is reachable."""
    await service.check()
    return ReadinessResponse(status="ready", deployment=service.deployment)
