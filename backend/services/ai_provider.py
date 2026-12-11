"""Groq-only structured output routing."""

import os
from typing import TypeVar

from pydantic import BaseModel

from services.ai_errors import AIConfigurationError
from services.groq_client import (
    DEFAULT_GROQ_MODEL,
    generate_structured_json_groq,
    is_groq_configured,
)

DEFAULT_AI_PROVIDER = "groq"
TModel = TypeVar("TModel", bound=BaseModel)


def resolve_ai_provider(provider: str | None = None) -> str:
    """Reject any provider except the single configured Groq integration."""
    resolved = (provider or os.getenv("AI_PROVIDER", DEFAULT_AI_PROVIDER)).strip().lower()
    if resolved != DEFAULT_AI_PROVIDER:
        raise AIConfigurationError("Only Groq is supported as an AI provider.")
    return DEFAULT_AI_PROVIDER


def is_ai_configured(
    provider: str | None = None,
    api_key: str | None = None,
) -> bool:
    """Return whether the configured Groq API key is usable."""
    try:
        resolve_ai_provider(provider)
    except AIConfigurationError:
        return False
    return is_groq_configured(api_key)


def get_default_model_for_provider(provider: str | None = None) -> str:
    """Return the configured Groq model."""
    resolve_ai_provider(provider)
    return os.getenv("GROQ_MODEL", DEFAULT_GROQ_MODEL).strip() or DEFAULT_GROQ_MODEL


def generate_structured_json(
    *,
    system_instruction: str,
    user_prompt: str,
    response_schema: type[TModel],
    provider: str | None = None,
    api_key: str | None = None,
    model: str | None = None,
    temperature: float = 0.2,
) -> TModel:
    """Generate Pydantic-validated structured output through Groq."""
    resolve_ai_provider(provider)
    return generate_structured_json_groq(
        system_instruction=system_instruction,
        user_prompt=user_prompt,
        response_schema=response_schema,
        api_key=api_key,
        model=model,
        temperature=temperature,
    )
