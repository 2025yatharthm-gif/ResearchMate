"""AI-powered research topic classification service."""

from typing import Any, Literal

from pydantic import BaseModel, Field

from prompts.prompts import (
    DEFAULT_PROMPT_VERSION,
    PROMPT_VERSIONS,
    build_classification_prompt,
    validate_prompt_version,
)
from services.ai_provider import generate_structured_json


class ResearchClassificationSchema(BaseModel):
    """Structured schema returned by Groq for research topic classification."""

    research_domain: str = Field(..., min_length=2)
    research_subdomain: str = Field(..., min_length=2)
    research_type: str = Field(..., min_length=2)
    research_objectives: list[str] = Field(..., min_length=1)
    main_research_keywords: list[str] = Field(..., min_length=1)
    related_concepts: list[str] = Field(..., min_length=1)
    recommended_search_focus: str = Field(..., min_length=5)
    research_complexity: Literal["Beginner", "Intermediate", "Advanced"]


def classify_research_topic(
    research_input: dict[str, Any],
    prompt_version: str = DEFAULT_PROMPT_VERSION,
    *,
    provider: str | None = None,
    api_key: str | None = None,
    model: str | None = None,
) -> dict[str, Any]:
    """Classify a research topic using the active AI provider and prompt version."""
    version = validate_prompt_version(prompt_version)
    system_instruction, user_prompt = build_classification_prompt(
        research_input=research_input,
        prompt_version=version,
    )

    result = generate_structured_json(
        system_instruction=system_instruction,
        user_prompt=user_prompt,
        response_schema=ResearchClassificationSchema,
        provider=provider,
        api_key=api_key,
        model=model,
        temperature=0.2,
    )

    payload = result.model_dump()
    payload["prompt_version"] = version
    payload["prompt_label"] = PROMPT_VERSIONS[version]["label"]
    payload["prompt_strategy"] = PROMPT_VERSIONS[version]["strategy"]
    return payload


