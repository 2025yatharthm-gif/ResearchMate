"""Provider-agnostic AI exception hierarchy for ResearchMate AI."""


class AIConfigurationError(RuntimeError):
    """Raised when the active AI provider is invalid or its API key is missing/rejected."""


class AIPermissionError(RuntimeError):
    """Raised when the AI provider denies access or billing/project permissions (HTTP 403)."""


class AIQuotaError(RuntimeError):
    """Raised when the AI provider rate limit or quota is exceeded (HTTP 429)."""


class AIServiceError(RuntimeError):
    """Raised when an AI provider call fails, times out, or returns invalid JSON/schema."""
