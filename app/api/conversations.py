from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
)

from app.core.dependencies import get_current_user
from app.models.user import User
from app.memory.conversation import get_history
from app.services.ownership_service import (
    owned_conversations,
    can_access,
)


router = APIRouter(
    prefix="/api/conversations",
    tags=["Conversations"],
)


@router.get("")
async def conversations(
    user: User = Depends(get_current_user),
):

    return {
        "conversations": await owned_conversations(
            user.id,
            user.role,
        )
    }


@router.get("/{conversation_id}/messages")
async def messages(
    conversation_id: UUID,
    limit: int = Query(default=20, ge=1, le=100),
    user: User = Depends(get_current_user),
):

    session_id = str(conversation_id)

    if not await can_access(
        session_id,
        user.id,
        user.role,
    ):
        raise HTTPException(
            status_code=404,
            detail="Conversation not found",
        )

    return {
        "conversation_id": session_id,
        "messages": await get_history(
            session_id,
            limit=limit,
        ),
    }
