"""Health check and system status endpoints."""

from flask import Blueprint, current_app, jsonify

from services.ai_provider import (
    DEFAULT_AI_PROVIDER,
    get_default_model_for_provider,
    is_ai_configured,
    resolve_ai_provider,
)
from services.groq_client import is_groq_configured

health_bp = Blueprint("health", __name__)


@health_bp.get("/api/health")
def health_check():
    """Return service health and integration configuration readiness."""
    cfg = current_app.config
    provider = resolve_ai_provider(cfg.get("AI_PROVIDER", DEFAULT_AI_PROVIDER))
    active_key = cfg.get("GROQ_API_KEY", "")
    active_model = cfg.get("GROQ_MODEL") or get_default_model_for_provider(provider)
    ai_ready = is_ai_configured(provider, active_key)

    return jsonify(
        {
            "status": "ok",
            "service": "ResearchMate AI Backend",
            "environment": cfg.get("FLASK_ENV", "development"),
            "integrations": {
                "ai_provider": provider,
                "ai_configured": ai_ready,
                "ai_model": active_model,
                "groq_configured": is_groq_configured(cfg.get("GROQ_API_KEY", "")),
            },
        }
    )
