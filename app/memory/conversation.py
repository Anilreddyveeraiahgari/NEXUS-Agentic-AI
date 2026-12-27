from sqlalchemy import select
from app.models.ownership import ConversationOwner

from app.core.database import AsyncSessionLocal
from app.models.database import Conversation, Message


async def create_conversation(
    title: str = "New conversation",
    owner_id: str | None = None,
) -> str:

    async with AsyncSessionLocal() as session:

        conversation = Conversation(
            title=title[:200]
        )

        session.add(conversation)
        await session.flush()
        if owner_id is not None:
            session.add(ConversationOwner(
                conversation_id=conversation.id,
                user_id=owner_id,
            ))
        await session.commit()

        return conversation.id


async def conversation_exists(
    conversation_id: str,
) -> bool:

    async with AsyncSessionLocal() as session:
        conversation = await session.get(
            Conversation,
            conversation_id,
        )

        return conversation is not None


async def save_message(
    conversation_id: str,
    role: str,
    content: str,
):

    if role not in {"user", "assistant"}:
        raise ValueError("Invalid message role")

    async with AsyncSessionLocal() as session:

        conversation = await session.get(
            Conversation,
            conversation_id,
        )

        if conversation is None:
            raise ValueError("Conversation not found")

        message = Message(
            conversation_id=conversation_id,
            role=role,
            content=content,
        )

        session.add(message)
        await session.commit()


async def get_history(
    conversation_id: str,
    limit: int = 10,
) -> list[dict]:

    limit = max(1, min(limit, 100))

    async with AsyncSessionLocal() as session:

        statement = (
            select(Message)
            .where(
                Message.conversation_id
                == conversation_id
            )
            .order_by(Message.id.desc())
            .limit(limit)
        )

        result = await session.execute(statement)
        messages = result.scalars().all()

        return [
            {
                "role": message.role,
                "content": message.content,
            }
            for message in reversed(messages)
        ]


async def list_conversations() -> list[dict]:

    async with AsyncSessionLocal() as session:

        result = await session.execute(
            select(Conversation).order_by(
                Conversation.created_at.desc()
            )
        )

        return [
            {
                "id": item.id,
                "title": item.title,
            }
            for item in result.scalars().all()
        ]
