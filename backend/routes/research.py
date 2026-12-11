"""Flask endpoints for persistent, evidence-grounded research conversations."""

from datetime import datetime
from typing import Any

from flask import Blueprint, current_app, jsonify, request

from prompts.prompts import (
    DEFAULT_PROMPT_VERSION,
    list_prompt_versions,
    validate_prompt_version,
)
from data.tool_database import get_all_tools
from services.ai_errors import (
    AIConfigurationError,
    AIPermissionError,
    AIQuotaError,
    AIServiceError,
)
from services.ai_provider import DEFAULT_AI_PROVIDER, resolve_ai_provider
from services.groq_client import DEFAULT_GROQ_MODEL
from services.query_generator import generate_boolean_queries
from services.research_classifier import classify_research_topic
from services.openalex_service import (
    MAX_RESULT_LIMIT,
    OpenAlexAPIError,
    OpenAlexRateLimitError,
    OpenAlexTimeoutError,
    discover_papers,
    score_paper_relevance,
)
from services.crossref_service import verify_paper_with_crossref
from services.research_report import REPORT_SECTIONS, generate_research_report
from services.session_store import (
    append_research_message,
    create_research_session,
    delete_research_session,
    get_research_session,
    list_research_sessions,
    update_research_session,
)
from services.tool_recommender import recommend_research_tools

research_bp = Blueprint("research", __name__)
MAX_CHAT_MESSAGE_LENGTH = 4000
MAX_SESSION_TITLE_LENGTH = 120


class RequestValidationError(ValueError):
    """Raised when a client payload fails validation."""


def _storage_path():
    return current_app.config["SESSION_STORE_PATH"]


def _ai_settings() -> tuple[str, str, str]:
    provider = resolve_ai_provider(current_app.config.get("AI_PROVIDER", DEFAULT_AI_PROVIDER))
    return (
        provider,
        current_app.config.get("GROQ_API_KEY", ""),
        current_app.config.get("GROQ_MODEL", DEFAULT_GROQ_MODEL),
    )


def _handle_service_error(exc: Exception):
    if isinstance(exc, (RequestValidationError, ValueError)):
        return jsonify({"error": str(exc), "error_code": "VALIDATION_ERROR"}), 400
    if isinstance(exc, AIConfigurationError):
        return jsonify({"error": str(exc), "error_code": "AI_API_KEY_MISSING"}), 503
    if isinstance(exc, AIPermissionError):
        return jsonify({"error": str(exc), "error_code": "AI_PERMISSION_DENIED"}), 403
    if isinstance(exc, AIQuotaError):
        return jsonify({"error": str(exc), "error_code": "AI_QUOTA_EXCEEDED"}), 429
    if isinstance(exc, AIServiceError):
        return jsonify({"error": str(exc), "error_code": "AI_SERVICE_ERROR"}), 502
    return jsonify({"error": "Unexpected internal server error.", "error_code": "INTERNAL_ERROR"}), 500


def _validate_research_input(payload: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise RequestValidationError("Request body must be a JSON object.")
    topic = str(payload.get("research_topic", "")).strip()
    if len(topic) < 3 or len(topic) > MAX_CHAT_MESSAGE_LENGTH:
        raise RequestValidationError(
            f"research_topic must be between 3 and {MAX_CHAT_MESSAGE_LENGTH} characters."
        )
    discipline = str(payload.get("academic_discipline", "Interdisciplinary")).strip()
    try:
        paper_count = int(payload.get("paper_count", 12))
        start_year = int(payload.get("start_year", datetime.now().year - 10))
        end_year = int(payload.get("end_year", datetime.now().year))
    except (TypeError, ValueError) as exc:
        raise RequestValidationError("Paper count and publication years must be integers.") from exc
    if not 1 <= paper_count <= MAX_RESULT_LIMIT:
        raise RequestValidationError(f"paper_count must be between 1 and {MAX_RESULT_LIMIT}.")
    if start_year < 1900 or end_year > datetime.now().year + 1 or start_year > end_year:
        raise RequestValidationError("Publication years must be a valid ascending range.")
    output_format = str(payload.get("output_format", "Literature Review")).strip()
    return {
        "research_topic": topic,
        "academic_discipline": discipline or "Interdisciplinary",
        "paper_count": paper_count,
        "start_year": start_year,
        "end_year": end_year,
        "output_format": output_format or "Literature Review",
    }


def _retrieve_papers(
    *,
    research_input: dict[str, Any],
    queries: list[dict[str, Any]],
    classification: dict[str, Any],
) -> list[dict[str, Any]]:
    papers = discover_papers(
        research_topic=research_input["research_topic"],
        search_queries=queries,
        start_year=research_input["start_year"],
        end_year=research_input["end_year"],
        result_limit=research_input["paper_count"],
    )
    keywords = [
        keyword
        for field in ("main_research_keywords", "related_concepts")
        for keyword in classification.get(field, [])
        if isinstance(keyword, str)
    ]
    for paper in papers:
        paper["relevance_score"] = score_paper_relevance(
            paper,
            research_input["research_topic"],
            keywords,
        )
        paper["crossref_verification"] = verify_paper_with_crossref(paper)
        paper.pop("abstract_inverted_index", None)
    papers.sort(key=lambda paper: paper["relevance_score"], reverse=True)
    for index, paper in enumerate(papers, start=1):
        paper["citation_id"] = f"P{index}"
    return papers


def _report_message(report: dict[str, Any]) -> str:
    return "\n\n".join(f"{section}: {report[section]}" for section in REPORT_SECTIONS)


def _get_session_or_404(session_id: str):
    session = get_research_session(session_id, storage_path=_storage_path())
    if session is None:
        return None, (jsonify({"error": "Research session not found.", "error_code": "SESSION_NOT_FOUND"}), 404)
    return session, None


@research_bp.get("/api/prompts")
def get_prompts():
    """Return research classification prompt metadata."""
    return jsonify({"prompts": list_prompt_versions()})


@research_bp.get("/api/tools")
def get_tools():
    """Return the eight public research-tool comparison records."""
    tools = get_all_tools()
    return jsonify({"tools": tools, "count": len(tools)})


@research_bp.post("/api/sessions")
def create_session():
    payload = request.get_json(silent=True) or {}
    if not isinstance(payload, dict):
        return jsonify({"error": "Request body must be a JSON object.", "error_code": "VALIDATION_ERROR"}), 400
    title = payload.get("title", "New research")
    if not isinstance(title, str):
        return jsonify({"error": "title must be a string.", "error_code": "VALIDATION_ERROR"}), 400
    session = create_research_session(title=title, storage_path=_storage_path())
    return jsonify(session), 201


@research_bp.get("/api/sessions")
def get_sessions():
    """List saved conversation summaries, optionally matching a search term."""
    sessions = list_research_sessions(
        search=request.args.get("q", ""),
        storage_path=_storage_path(),
    )
    return jsonify({"sessions": sessions, "count": len(sessions)})


@research_bp.get("/api/sessions/<session_id>")
def get_session(session_id: str):
    session, error_response = _get_session_or_404(session_id)
    if error_response:
        return error_response
    return jsonify(session)


@research_bp.patch("/api/sessions/<session_id>")
def update_session(session_id: str):
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict) or not payload:
        return jsonify({"error": "Request body must contain session fields.", "error_code": "VALIDATION_ERROR"}), 400
    updates: dict[str, Any] = {}
    if "title" in payload:
        title = payload["title"]
        if not isinstance(title, str) or not title.strip() or len(title.strip()) > MAX_SESSION_TITLE_LENGTH:
            return jsonify(
                {"error": f"title must contain 1 to {MAX_SESSION_TITLE_LENGTH} characters.", "error_code": "VALIDATION_ERROR"}
            ), 400
        updates["title"] = title.strip()
    if "is_pinned" in payload:
        if not isinstance(payload["is_pinned"], bool):
            return jsonify({"error": "is_pinned must be a boolean.", "error_code": "VALIDATION_ERROR"}), 400
        updates["is_pinned"] = payload["is_pinned"]
    if set(payload) != set(updates):
        return jsonify({"error": "Only title and is_pinned may be updated.", "error_code": "VALIDATION_ERROR"}), 400
    session = update_research_session(session_id, updates, storage_path=_storage_path())
    if session is None:
        return jsonify({"error": "Research session not found.", "error_code": "SESSION_NOT_FOUND"}), 404
    return jsonify(session)


@research_bp.delete("/api/sessions/<session_id>")
def remove_session(session_id: str):
    if not delete_research_session(session_id, storage_path=_storage_path()):
        return jsonify({"error": "Research session not found.", "error_code": "SESSION_NOT_FOUND"}), 404
    return "", 204


@research_bp.post("/api/sessions/<session_id>/messages")
def send_message(session_id: str):
    session, error_response = _get_session_or_404(session_id)
    if error_response:
        return error_response
    payload = request.get_json(silent=True)
    message = payload.get("message") if isinstance(payload, dict) else None
    if not isinstance(message, str) or not message.strip():
        return jsonify({"error": "message is required.", "error_code": "VALIDATION_ERROR"}), 400
    message = message.strip()
    if len(message) > MAX_CHAT_MESSAGE_LENGTH:
        return jsonify(
            {"error": f"message must be {MAX_CHAT_MESSAGE_LENGTH} characters or fewer.", "error_code": "VALIDATION_ERROR"}
        ), 400

    session = append_research_message(
        session_id,
        role="user",
        content=message,
        storage_path=_storage_path(),
    )
    if session is None:
        return jsonify({"error": "Research session not found.", "error_code": "SESSION_NOT_FOUND"}), 404

    try:
        provider, api_key, model = _ai_settings()
        research_input = session.get("input")
        classification = session.get("classification")
        queries = session.get("boolean_queries", [])
        papers = session.get("papers", [])
        tool_recommendations = session.get("tool_recommendations")
        attach_tool_recommendations = not any(
            message.get("tool_recommendations")
            for message in session.get("messages", [])
            if message.get("role") == "assistant"
        )

        if research_input is None:
            research_input = _validate_research_input({"research_topic": message})
            prompt_version = DEFAULT_PROMPT_VERSION
            classification = classify_research_topic(
                research_input,
                prompt_version=prompt_version,
                provider=provider,
                api_key=api_key,
                model=model,
            )
            queries = generate_boolean_queries(
                research_input,
                classification,
                provider=provider,
                api_key=api_key,
                model=model,
            )
            session = update_research_session(
                session_id,
                {
                    "input": research_input,
                    "prompt_version": prompt_version,
                    "classification": classification,
                    "boolean_queries": queries,
                },
                storage_path=_storage_path(),
            )

        if not tool_recommendations and classification:
            tool_recommendations = recommend_research_tools(
                research_input,
                classification,
            )
            session = update_research_session(
                session_id,
                {"tool_recommendations": tool_recommendations},
                storage_path=_storage_path(),
            )
            attach_tool_recommendations = True

        if not papers:
            papers = _retrieve_papers(
                research_input=research_input,
                queries=queries,
                classification=classification or {},
            )
            session = update_research_session(
                session_id,
                {"papers": papers},
                storage_path=_storage_path(),
            )

        if not papers:
            response_text = (
                "OpenAlex returned no publications for this research topic and date range. "
                "I can’t produce evidence-based findings or references without retrieved sources. "
                "Try refining the topic or widening the publication period."
            )
            message_metadata = (
                {"tool_recommendations": tool_recommendations}
                if attach_tool_recommendations
                else {}
            )
            session = append_research_message(
                session_id,
                role="assistant",
                content=response_text,
                storage_path=_storage_path(),
                papers=[],
                classification=classification,
                boolean_queries=queries,
                **message_metadata,
            )
            return jsonify(session)

        report = generate_research_report(
            question=message,
            conversation_history=session["messages"][:-1],
            classification=classification or {},
            papers=papers,
            api_key=api_key,
            model=model,
        )
        session = update_research_session(
            session_id,
            {"report": report, "papers": papers},
            storage_path=_storage_path(),
        )
        message_metadata = (
            {"tool_recommendations": tool_recommendations}
            if attach_tool_recommendations
            else {}
        )
        session = append_research_message(
            session_id,
            role="assistant",
            content=_report_message(report),
            storage_path=_storage_path(),
            report=report,
            papers=papers,
            classification=classification,
            boolean_queries=queries,
            **message_metadata,
        )
        return jsonify(session)
    except (OpenAlexTimeoutError, OpenAlexRateLimitError, OpenAlexAPIError) as exc:
        code = (
            "OPENALEX_TIMEOUT"
            if isinstance(exc, OpenAlexTimeoutError)
            else "OPENALEX_RATE_LIMIT"
            if isinstance(exc, OpenAlexRateLimitError)
            else "OPENALEX_API_ERROR"
        )
        status = 504 if isinstance(exc, OpenAlexTimeoutError) else 429 if isinstance(exc, OpenAlexRateLimitError) else 502
        return jsonify({"error": str(exc), "error_code": code}), status
    except (AIConfigurationError, AIPermissionError, AIQuotaError, AIServiceError, RequestValidationError) as exc:
        return _handle_service_error(exc)


@research_bp.post("/api/classify")
def classify_endpoint():
    try:
        payload = request.get_json(silent=True)
        research_input = _validate_research_input(payload)
        prompt_version = validate_prompt_version(payload.get("prompt_version"))
        provider, api_key, model = _ai_settings()
        classification = classify_research_topic(
            research_input,
            prompt_version=prompt_version,
            provider=provider,
            api_key=api_key,
            model=model,
        )
        return jsonify(
            {
                "input": research_input,
                "prompt_version": prompt_version,
                "classification": classification,
            }
        )
    except Exception as exc:
        return _handle_service_error(exc)


@research_bp.post("/api/generate-queries")
def generate_queries_endpoint():
    try:
        payload = request.get_json(silent=True)
        research_input = _validate_research_input(payload)
        classification = payload.get("classification")
        if not isinstance(classification, dict):
            raise RequestValidationError("classification object is required.")
        provider, api_key, model = _ai_settings()
        queries = generate_boolean_queries(
            research_input,
            classification,
            provider=provider,
            api_key=api_key,
            model=model,
        )
        return jsonify({"boolean_queries": queries})
    except Exception as exc:
        return _handle_service_error(exc)
