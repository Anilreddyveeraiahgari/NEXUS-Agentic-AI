import re


SECRET_PATTERNS = (
    r"sk-[A-Za-z0-9_-]{20,}",
    r"AKIA[0-9A-Z]{16}",
    r"ghp_[A-Za-z0-9]{30,}",
    r"(?i)(password|api_key|secret_key)\s*[:=]\s*\S+",
)


def sanitize_output(answer: str) -> str:

    # Remove explicitly marked reasoning sections.
    answer = re.sub(
        r"<think>.*?</think>",
        "",
        answer,
        flags=re.DOTALL | re.IGNORECASE,
    )

    # Handle observed output with a closing tag only.
    if "</think>" in answer.lower():
        answer = re.split(
            r"</think>",
            answer,
            flags=re.IGNORECASE,
        )[-1]

    # Suppress incomplete marked reasoning.
    answer = re.sub(
        r"<think>.*$",
        "",
        answer,
        flags=re.DOTALL | re.IGNORECASE,
    )

    for pattern in SECRET_PATTERNS:
        answer = re.sub(
            pattern,
            "[REDACTED]",
            answer,
        )

    return answer.strip()
