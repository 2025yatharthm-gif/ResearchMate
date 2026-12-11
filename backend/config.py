"""Application configuration loaded from environment variables."""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")


class Config:
    """Base configuration for the ResearchMate AI Flask backend."""

    FLASK_ENV = os.getenv("FLASK_ENV", "development")
    PORT = int(os.getenv("BACKEND_PORT", "5001"))
    CORS_ORIGINS = [
        origin.strip()
        for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
        if origin.strip()
    ]

    AI_PROVIDER = os.getenv("AI_PROVIDER", "groq").strip().lower()

    GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
    GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
    SESSION_STORE_PATH = Path(
        os.getenv(
            "RESEARCH_SESSION_FILE",
            str(Path(__file__).resolve().parent / "instance" / "research_sessions.json"),
        )
    )
