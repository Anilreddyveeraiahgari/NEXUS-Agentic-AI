from fastapi import APIRouter, Depends, HTTPException

from app.core.config import settings
from app.core.dependencies import get_current_user
from app.core.limits import chat_slot
from app.core.metrics import CHAT_COUNT, TOOL_CALL_COUNT
from app.models.schemas import ChatRequest, ChatResponse
from app.models.user import User
from app.services.ownership_service import can_access
from app.services.secure_agent import secure_chat


router = APIRouter(
    prefix="/api",
    tags=["Chat"],
)


@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    user: User = Depends(get_current_user),
):

    conversation_id = (
        str(request.conversation_id)
        if request.conversation_id
        else None
    )

    if conversation_id:
        allowed = await can_access(
            conversation_id,
            user.id,
            user.role,
        )

        if not allowed:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found",
            )

    async with chat_slot(
        f"user:{user.id}",
        limit=30,
    ):

        try:
            result = await secure_chat(
                query=request.query,
                conversation_id=conversation_id,
                owner_id=user.id,
            )

        except ValueError as error:
            raise HTTPException(
                status_code=400,
                detail=str(error),
            ) from error

    if settings.enable_metrics:
        CHAT_COUNT.labels(status=result["status"]).inc()
        TOOL_CALL_COUNT.inc(result.get("tool_calls", 0))

    return result
