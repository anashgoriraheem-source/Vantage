"""Foundational security helpers.

Phase 1 implements transport/config protections only (CORS, trusted hosts,
security headers, request-size limits, safe errors, docs gating). Authentication
and authorisation are *interfaces planned for later phases* — no fake auth,
no password storage, and no user model exists in Phase 1.
"""

from app.core.config import Settings

SECURITY_HEADERS: dict[str, str] = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store",
}


def docs_enabled(settings: Settings) -> bool:
    return settings.docs_enabled


def cors_origins(settings: Settings) -> list[str]:
    return list(settings.CORS_ORIGINS)


def trusted_hosts(settings: Settings) -> list[str]:
    return [h for h in settings.ALLOWED_HOSTS if h and h != "*"]
