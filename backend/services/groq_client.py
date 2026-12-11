"""Official Groq Python SDK client with strict structured JSON output handling."""

import json
import os
from typing import Any, TypeVar

import groq
from groq import Groq
from pydantic import BaseModel, ValidationError

from services.ai_errors import (
    AIConfigurationError,
    AIPermissionError,
    AIQuotaError,
    AIServiceError,
)

PLACEHOLDER_GROQ_KEYS = {"", "your_groq_api_key_here", "REPLACE_ME"}
DEFAULT_GROQ_MODEL = "openai/gpt-oss-120b"

TModel = TypeVar("TModel", bound=BaseModel)


def is_groq_configured(api_key: str | None = None) -> bool:
    """Return True when a non-placeholder Groq API key is configured."""
    resolved = (api_key if api_key is not None else os.getenv("GROQ_API_KEY", "")).strip()
    return resolved not in PLACEHOLDER_GROQ_KEYS


def get_groq_client(api_key: str | None = None) -> Groq:
    """Instantiate the official Groq client after validating GROQ_API_KEY."""
    resolved = (api_key if api_key is not None else os.getenv("GROQ_API_KEY", "")).strip()
    if not is_groq_configured(resolved):
        raise AIConfigurationError(
            "Groq API key is not configured. Set a valid GROQ_API_KEY in backend/.env "
            "and restart the Flask backend."
        )
    return Groq(api_key=resolved)


def to_strict_json_schema(schema: Any) -> Any:
    """Normalize a Pydantic JSON schema for Groq strict json_schema mode."""
    if isinstance(schema, dict):
        sanitized: dict[str, Any] = {}
        for key, value in schema.items():
            if key in ("minLength", "maxLength", "minItems", "maxItems"):
                continue
            sanitized[key] = to_strict_json_schema(value)
        if sanitized.get("type") == "object":
            sanitized["additionalProperties"] = False
            props = sanitized.get("properties", {})
            sanitized["required"] = list(props.keys())
        return sanitized
    if isinstance(schema, list):
        return [to_strict_json_schema(item) for item in schema]
    return schema


def generate_structured_json_groq(
    *,
    system_instruction: str,
    user_prompt: str,
    response_schema: type[TModel],
    api_key: str | None = None,
    model: str | None = None,
    temperature: float = 0.2,
) -> TModel:
    """Call Groq Chat Completions with structured JSON output and validate via Pydantic."""
    client = get_groq_client(api_key=api_key)
    model_name = (model or os.getenv("GROQ_MODEL", DEFAULT_GROQ_MODEL)).strip()
    strict_schema = to_strict_json_schema(response_schema.model_json_schema())

    try:
        completion = client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": system_instruction},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": response_schema.__name__,
                    "strict": True,
                    "schema": strict_schema,
                },
            },
        )
    except groq.RateLimitError as exc:
        raise AIQuotaError(
            f"Groq API rate limit or quota exceeded for model '{model_name}'. "
            f"Wait briefly and retry, or switch GROQ_MODEL in backend/.env. Details: {exc}"
        ) from exc
    except groq.AuthenticationError as exc:
        raise AIConfigurationError(
            "Groq API key was rejected by Groq. Verify GROQ_API_KEY in backend/.env."
        ) from exc
    except groq.PermissionDeniedError as exc:
        raise AIPermissionError(
            f"Groq API permission denied for model '{model_name}': {exc}"
        ) from exc
    except (groq.BadRequestError, groq.NotFoundError) as exc:
        raise AIServiceError(
            f"Groq rejected the request for model '{model_name}': {exc}"
        ) from exc
    except (groq.APIConnectionError, groq.APITimeoutError) as exc:
        raise AIServiceError(
            f"Unable to connect to Groq API: {exc}"
        ) from exc
    except groq.APIError as exc:
        raise AIServiceError(
            f"Groq API error for model '{model_name}': {exc}"
        ) from exc
    except Exception as exc:  # pragma: no cover - defensive transport wrapper
        raise AIServiceError(f"Unexpected error calling Groq API: {exc}") from exc

    if not completion.choices:
        raise AIServiceError("Groq returned no completion choices.")

    raw_content = (completion.choices[0].message.content or "").strip()
    if not raw_content:
        raise AIServiceError("Groq returned an empty response.")

    try:
        payload = json.loads(raw_content)
    except json.JSONDecodeError as exc:
        raise AIServiceError(
            f"Groq returned invalid JSON: {exc}"
        ) from exc

    try:
        return response_schema.model_validate(payload)
    except ValidationError as exc:
        raise AIServiceError(
            f"Groq JSON response did not match expected schema '{response_schema.__name__}': {exc}"
        ) from exc
