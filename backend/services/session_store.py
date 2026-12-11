"""Atomic JSON persistence for research conversations."""

import json
import os
import tempfile
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal
from uuid import uuid4

Role = Literal["user", "assistant"]
_STORE_LOCK = threading.RLock()
_DEFAULT_STORE_PATH = Path(__file__).resolve().parents[1] / "instance" / "research_sessions.json"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _read_sessions(storage_path: str | Path | None) -> list[dict[str, Any]]:
    path = Path(storage_path) if storage_path else _DEFAULT_STORE_PATH
    try:
        contents = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return []
    except OSError as exc:
        raise RuntimeError(f"Could not read research session storage: {exc}") from exc

    try:
        payload = json.loads(contents)
    except json.JSONDecodeError as exc:
        raise RuntimeError("Research session storage contains invalid JSON.") from exc
    if not isinstance(payload, dict) or not isinstance(payload.get("sessions"), list):
        raise RuntimeError("Research session storage has an invalid format.")
    return [
        session
        for session in payload["sessions"]
        if isinstance(session, dict) and isinstance(session.get("session_id"), str)
    ]


def _write_sessions(
    sessions: list[dict[str, Any]],
    storage_path: str | Path | None,
) -> None:
    path = Path(storage_path) if storage_path else _DEFAULT_STORE_PATH
    temporary_path: str | None = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as temporary_file:
            temporary_path = temporary_file.name
            json.dump({"sessions": sessions}, temporary_file, ensure_ascii=False)
            temporary_file.flush()
            os.fsync(temporary_file.fileno())
        os.replace(temporary_path, path)
    except OSError as exc:
        raise RuntimeError(f"Could not save research session storage: {exc}") from exc
    finally:
        if temporary_path and os.path.exists(temporary_path):
            os.unlink(temporary_path)


def create_research_session(
    *,
    title: str = "New research",
    storage_path: str | Path | None = None,
) -> dict[str, Any]:
    """Create and persist an empty conversation."""
    now = _now()
    session = {
        "session_id": str(uuid4()),
        "created_at": now,
        "updated_at": now,
        "title": title.strip()[:120] or "New research",
        "is_pinned": False,
        "input": None,
        "prompt_version": None,
        "classification": None,
        "boolean_queries": [],
        "tool_recommendations": None,
        "papers": [],
        "report": None,
        "messages": [],
    }
    with _STORE_LOCK:
        sessions = _read_sessions(storage_path)
        sessions.insert(0, session)
        _write_sessions(sessions, storage_path)
    return session


def list_research_sessions(
    *,
    search: str = "",
    storage_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Return conversation summaries, matching titles or message text when searched."""
    with _STORE_LOCK:
        sessions = _read_sessions(storage_path)
    term = search.strip().casefold()
    if term:
        sessions = [
            session
            for session in sessions
            if term in str(session.get("title", "")).casefold()
            or any(term in str(message.get("content", "")).casefold() for message in session.get("messages", []))
        ]
    sessions.sort(
        key=lambda item: (
            bool(item.get("is_pinned")),
            str(item.get("updated_at", item.get("created_at", ""))),
        ),
        reverse=True,
    )
    return [
        {
            **{
                key: value
                for key, value in session.items()
                if key not in {
                    "messages",
                    "papers",
                    "report",
                    "classification",
                    "boolean_queries",
                    "tool_recommendations",
                }
            },
            "message_count": len(session.get("messages", [])),
            "last_message": (
                session.get("messages", [])[-1].get("content", "")
                if session.get("messages")
                else ""
            ),
        }
        for session in sessions
    ]


def get_research_session(
    session_id: str,
    *,
    storage_path: str | Path | None = None,
) -> dict[str, Any] | None:
    """Load a persisted conversation by its ID."""
    with _STORE_LOCK:
        return next(
            (
                session
                for session in _read_sessions(storage_path)
                if session["session_id"] == session_id
            ),
            None,
        )


def update_research_session(
    session_id: str,
    updates: dict[str, Any],
    *,
    storage_path: str | Path | None = None,
) -> dict[str, Any] | None:
    """Update approved session fields and atomically persist the conversation."""
    allowed_fields = {
        "title",
        "is_pinned",
        "input",
        "prompt_version",
        "classification",
        "boolean_queries",
        "tool_recommendations",
        "papers",
        "report",
    }
    if not set(updates).issubset(allowed_fields):
        raise ValueError("Unsupported research session field.")
    with _STORE_LOCK:
        sessions = _read_sessions(storage_path)
        session = next(
            (item for item in sessions if item["session_id"] == session_id),
            None,
        )
        if session is None:
            return None
        session.update(updates)
        session["updated_at"] = _now()
        _write_sessions(sessions, storage_path)
        return session


def append_research_message(
    session_id: str,
    *,
    role: Role,
    content: str,
    storage_path: str | Path | None = None,
    **metadata: Any,
) -> dict[str, Any] | None:
    """Append a user or assistant message to a persisted conversation."""
    if role not in {"user", "assistant"}:
        raise ValueError("Message role must be user or assistant.")
    allowed_metadata = {
        "report",
        "papers",
        "classification",
        "boolean_queries",
        "tool_recommendations",
    }
    if not set(metadata).issubset(allowed_metadata):
        raise ValueError("Unsupported research message metadata.")
    with _STORE_LOCK:
        sessions = _read_sessions(storage_path)
        session = next(
            (item for item in sessions if item["session_id"] == session_id),
            None,
        )
        if session is None:
            return None
        message = {
            "message_id": str(uuid4()),
            "role": role,
            "content": content,
            "created_at": _now(),
            **metadata,
        }
        session.setdefault("messages", []).append(message)
        if role == "user" and len(session["messages"]) == 1 and session.get("title") == "New research":
            session["title"] = content.strip().splitlines()[0][:80] or "New research"
        session["updated_at"] = _now()
        _write_sessions(sessions, storage_path)
        return session


def delete_research_session(
    session_id: str,
    *,
    storage_path: str | Path | None = None,
) -> bool:
    """Delete a conversation and its persisted messages."""
    with _STORE_LOCK:
        sessions = _read_sessions(storage_path)
        remaining = [item for item in sessions if item["session_id"] != session_id]
        if len(remaining) == len(sessions):
            return False
        _write_sessions(remaining, storage_path)
        return True
