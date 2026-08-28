"""Sanitize provider errors before they cross a service boundary."""

from __future__ import annotations

import re

_URL_CREDENTIALS = re.compile(r"(?P<scheme>[a-z][a-z0-9+.-]*://)[^/@\s]+@", re.I)
_BEARER_TOKEN = re.compile(r"(?i)\bbearer\s+[a-z0-9._~+/-]+")
_SECRET_ASSIGNMENT = re.compile(
    r"(?i)\b(api[_-]?key|authorization|password|secret|token)"
    r"\s*([=:])\s*([^\s,;]+)"
)
_WINDOWS_PATH = re.compile(r"(?i)\b[A-Z]:\\(?:[^\\\s]+\\)*[^\s,;]*")
_SENSITIVE_POSIX_PATH = re.compile(
    r"(?<![\w.-])/(?:home|root|tmp|var/tmp|Users)/[^\s,;]+"
)


def sanitize_error_detail(value: str | None, *, max_length: int = 500) -> str | None:
    """Remove common credentials and private absolute paths from an error."""

    if not value:
        return None
    sanitized = " ".join(value.split())
    sanitized = _URL_CREDENTIALS.sub(r"\g<scheme><redacted>@", sanitized)
    sanitized = _BEARER_TOKEN.sub("Bearer <redacted>", sanitized)
    sanitized = _SECRET_ASSIGNMENT.sub(r"\1\2<redacted>", sanitized)
    sanitized = _WINDOWS_PATH.sub("<path>", sanitized)
    sanitized = _SENSITIVE_POSIX_PATH.sub("<path>", sanitized)
    if max_length < 1:
        return ""
    if len(sanitized) > max_length:
        return sanitized[: max_length - 1] + "…"
    return sanitized
