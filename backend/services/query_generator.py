"""AI-powered Boolean academic search query generator."""

import re
from typing import Any

from pydantic import BaseModel, Field

from prompts.prompts import build_boolean_query_prompt
from services.ai_provider import generate_structured_json

BOOLEAN_TOKEN_PATTERN = re.compile(r"\b(AND|OR|NOT)\b")


class BooleanQueryItem(BaseModel):
    """Single structured Boolean search query."""

    focus: str = Field(..., min_length=2)
    query: str = Field(..., min_length=5)
    target_scope: str = Field(..., min_length=2)
    operators_used: list[str] = Field(default_factory=list)
    rationale: str = Field(..., min_length=5)


class BooleanQueryBatch(BaseModel):
    """4-6 structured academic Boolean queries."""

    queries: list[BooleanQueryItem] = Field(..., min_length=4, max_length=6)


def generate_boolean_queries(
    research_input: dict[str, Any],
    classification: dict[str, Any],
    *,
    provider: str | None = None,
    api_key: str | None = None,
    model: str | None = None,
) -> list[dict[str, Any]]:
    """Generate 4-6 optimized academic Boolean search queries using the active AI provider."""
    system_instruction, user_prompt = build_boolean_query_prompt(
        research_input=research_input,
        classification=classification,
    )

    batch = generate_structured_json(
        system_instruction=system_instruction,
        user_prompt=user_prompt,
        response_schema=BooleanQueryBatch,
        provider=provider,
        api_key=api_key,
        model=model,
        temperature=0.3,
    )

    normalized_queries: list[dict[str, Any]] = []
    for index, item in enumerate(batch.queries, start=1):
        detected_ops = sorted(set(BOOLEAN_TOKEN_PATTERN.findall(item.query)))
        normalized_queries.append(
            {
                "id": f"query_{index}",
                "focus": item.focus,
                "query": item.query.strip(),
                "target_scope": item.target_scope,
                "operators_used": detected_ops or item.operators_used,
                "rationale": item.rationale,
                "date_filter_hint": f"{research_input['start_year']}–{research_input['end_year']}",
            }
        )

    return normalized_queries
