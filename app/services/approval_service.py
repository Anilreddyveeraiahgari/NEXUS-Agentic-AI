from datetime import datetime, timezone

from sqlalchemy import select, update

from app.core.database import AsyncSessionLocal
from app.models.approval import Approval


async def create_approval(
    query: str,
    reason: str,
) -> str:

    async with AsyncSessionLocal() as session:

        approval = Approval(
            query=query,
            reason=reason,
            status="pending",
        )

        session.add(approval)
        await session.commit()

        return approval.id


async def list_approvals() -> list[dict]:

    async with AsyncSessionLocal() as session:

        result = await session.execute(
            select(Approval).order_by(
                Approval.created_at.desc()
            )
        )

        return [
            {
                "id": item.id,
                "query": item.query,
                "reason": item.reason,
                "status": item.status,
            }
            for item in result.scalars().all()
        ]


async def decide_approval(
    approval_id: str,
    approved: bool,
) -> dict:

    status = "approved" if approved else "rejected"

    async with AsyncSessionLocal() as session:

        result = await session.execute(
            update(Approval)
            .where(
                Approval.id == approval_id,
                Approval.status == "pending",
            )
            .values(
                status=status,
                decided_at=datetime.now(timezone.utc),
            )
        )

        if result.rowcount != 1:
            await session.rollback()
            raise ValueError(
                "Approval not found or already decided"
            )

        await session.commit()

        return {
            "id": approval_id,
            "status": status,
        }
