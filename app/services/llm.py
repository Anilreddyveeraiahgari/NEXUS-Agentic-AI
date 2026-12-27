from functools import lru_cache

from langchain_ollama import ChatOllama

from app.core.config import settings


@lru_cache(maxsize=1)
def get_llm() -> ChatOllama:
    return ChatOllama(
        model=settings.ollama_model,
        base_url=settings.ollama_base_url,
        temperature=settings.llm_temperature,
        reasoning=False,
        num_predict=512,
        num_ctx=4096,
        keep_alive="15m",
        client_kwargs={
            "timeout": settings.llm_timeout
        },
    )


# NEXUS_PROVIDER_SWITCH

from functools import lru_cache as provider_cache

from app.services.groq_provider import (
    get_groq_llm,
    get_provider_setting,
)

get_ollama_llm = get_llm


@provider_cache(maxsize=1)
def get_llm():
    provider = get_provider_setting(
        "NEXUS_LLM_PROVIDER",
        "ollama",
    ).lower()

    if provider == "groq":
        return get_groq_llm()

    if provider == "ollama":
        return get_ollama_llm()

    raise ValueError("Unsupported LLM provider")
