from sqlalchemy import select, or_

from app.core.database import AsyncSessionLocal
from app.models.database import Conversation
from app.models.ownership import ConversationOwner


def ownership_filter(user_id, role):
    owned = ConversationOwner.user_id == user_id

    if role == "admin":
        return or_(
            owned,
            ConversationOwner.conversation_id.is_(None),
        )

    return owned


async def can_access(conversation_id, user_id, role):

    async with AsyncSessionLocal() as session:

        statement = (
            select(Conversation.id)
            .outerjoin(
                ConversationOwner,
                ConversationOwner.conversation_id
                == Conversation.id,
            )
            .where(
                Conversation.id == conversation_id,
                ownership_filter(user_id, role),
            )
        )

        result = await session.execute(statement)

        return result.scalar_one_or_none() is not None


async def owned_conversations(user_id, role):

    async with AsyncSessionLocal() as session:

        statement = (
            select(Conversation)
            .outerjoin(
                ConversationOwner,
                ConversationOwner.conversation_id
                == Conversation.id,
            )
            .where(ownership_filter(user_id, role))
            .order_by(Conversation.created_at.desc())
            .limit(100)
        )

        result = await session.execute(statement)

        return [
            {"id": item.id, "title": item.title}
            for item in result.scalars().all()
        ]
