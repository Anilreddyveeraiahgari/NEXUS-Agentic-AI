from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):

    query: str = Field(
        min_length=1,
        max_length=8000,
    )

    conversation_id: UUID | None = None


class ChatResponse(BaseModel):

    status: Literal[
        "completed",
        "blocked",
        "approval_required",
    ]

    conversation_id: str | None = None
    run_id: str | None = None
    answer: str | None = None
    reason: str | None = None
    approval_id: str | None = None

    agents: list[str] = Field(
        default_factory=list
    )

    tool_calls: int = 0
    steps: int = 0


class ApprovalRequest(BaseModel):

    approved: bool


class HealthResponse(BaseModel):

    status: str
