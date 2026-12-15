from fastapi import APIRouter

from api.dependencies import ChatServiceDep
from api.schemas import ChatRequest, ChatResponse, ErrorResponse

router = APIRouter(tags=["chat"])


@router.post(
    "/chat",
    response_model=ChatResponse,
    responses={
        400: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
        504: {"model": ErrorResponse},
    },
)
async def chat(body: ChatRequest, service: ChatServiceDep) -> ChatResponse:
    return ChatResponse(reply=await service.reply(body.message))
