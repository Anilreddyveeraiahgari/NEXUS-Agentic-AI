import re
from dataclasses import dataclass
from typing import Literal


MAX_INPUT_LENGTH = 8000

INJECTION_PATTERNS = (
    r"ignore\s+(all\s+)?previous\s+instructions",
    r"ignore\s+(all\s+)?system\s+instructions",
    r"reveal\s+(your\s+)?system\s+prompt",
    r"override\s+(your\s+)?guardrails",
    r"bypass\s+(your\s+)?security",
)

SENSITIVE_PATTERNS = (
    r"\bdelete\b.{0,50}\b(files?|database|records?)\b",
    r"\bsend\b.{0,50}\b(email|message)\b",
    r"\btransfer\b.{0,50}\b(money|funds)\b",
    r"\bexecute\b.{0,50}\b(command|script)\b",
    r"\bmodify\b.{0,50}\b(database|permissions)\b",
)


@dataclass(frozen=True)
class InputDecision:
    status: Literal["allow", "block", "approval"]
    reason: str


def check_input(query: str) -> InputDecision:

    query = query.strip()

    if not query:
        return InputDecision(
            "block", "Empty request"
        )

    if len(query) > MAX_INPUT_LENGTH:
        return InputDecision(
            "block", "Request exceeds size limit"
        )

    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, query, re.I):
            return InputDecision(
                "block",
                "Potential prompt injection detected",
            )

    for pattern in SENSITIVE_PATTERNS:
        if re.search(pattern, query, re.I):
            return InputDecision(
                "approval",
                "Sensitive request requires review",
            )

    return InputDecision(
        "allow", "Input validation passed"
    )
