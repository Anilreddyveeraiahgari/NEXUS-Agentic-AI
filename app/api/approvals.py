from uuid import UUID

from fastapi import APIRouter, HTTPException

from app.models.schemas import ApprovalRequest

from app.services.approval_service import (
    list_approvals,
    decide_approval,
)


router = APIRouter(
    prefix="/api/approvals",
    tags=["Human Approvals"],
)


@router.get("")
async def approvals():

    return {
        "approvals": await list_approvals()
    }


@router.post("/{approval_id}/decision")
async def approval_decision(
    approval_id: UUID,
    request: ApprovalRequest,
):

    try:

        return await decide_approval(
            approval_id=str(approval_id),
            approved=request.approved,
        )

    except ValueError as error:

        raise HTTPException(
            status_code=409,
            detail=str(error),
        ) from error
