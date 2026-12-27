import os

from functools import lru_cache
from pathlib import Path
from dotenv import dotenv_values
from langchain_groq import ChatGroq


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def get_provider_setting(name, default=""):
    local = dotenv_values(PROJECT_ROOT / ".env")
    return os.environ.get(
        name,
        local.get(name) or default,
    )


@lru_cache(maxsize=1)
def get_groq_llm():
    key = get_provider_setting("GROQ_API_KEY")

    if not key:
        raise RuntimeError("Groq API key is not configured")

    return ChatGroq(rate_limiter=GROQ_RATE_LIMITER, 
        model=get_provider_setting(
            "GROQ_MODEL",
            "openai/gpt-oss-20b",
        ),
        api_key=key,
        temperature=0.1,
        max_tokens=1200,
        reasoning_format="hidden",
        reasoning_effort="low",
        timeout=45,
        max_retries=0,
    )

from app.services.groq_throttle import GROQ_RATE_LIMITER
