from app.core.config import settings
from app.core.logging import get_logger

from app.guardrails.input import check_input
from app.guardrails.output import sanitize_output

from app.services.agent_service import run_conversation
from app.services.approval_service import create_approval


logger = get_logger(__name__)


async def secure_chat(
    query: str,
    conversation_id: str | None = None,
    owner_id: str | None = None,
) -> dict:

    if settings.enable_guardrails:

        decision = check_input(query)

        if decision.status == "block":

            logger.warning(
                "request_blocked",
                reason=decision.reason,
            )

            return {
                "status": "blocked",
                "reason": decision.reason,
            }

        if decision.status == "approval":

            if not settings.enable_hitl:
                return {
                    "status": "blocked",
                    "reason": "Approval service disabled",
                }

            approval_id = await create_approval(
                query=query,
                reason=decision.reason,
            )

            logger.info(
                "approval_required",
                approval_id=approval_id,
            )

            return {
                "status": "approval_required",
                "approval_id": approval_id,
                "reason": decision.reason,
            }

    result = await run_conversation(
        query=query,
        conversation_id=conversation_id,
        owner_id=owner_id,
    )

    return {
        **result,
        "status": "completed",
    }
