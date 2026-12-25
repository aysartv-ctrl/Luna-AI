"""Provider error classification."""

from __future__ import annotations


class ProviderError(RuntimeError):
    def __init__(self, message: str, kind: str = "unknown", status_code: int | None = None):
        super().__init__(message)
        self.kind = kind
        self.status_code = status_code


def classify_status(status_code: int, body: str) -> ProviderError:
    lowered = body.lower()
    if status_code in {401, 403} or "invalid api key" in lowered or "unauthorized" in lowered:
        return ProviderError("Invalid or missing provider credentials", "auth", status_code)
    if status_code == 429 or "rate limit" in lowered:
        return ProviderError("Provider rate limit reached", "rate_limit", status_code)
    if status_code >= 500:
        return ProviderError("Provider service is unavailable", "unavailable", status_code)
    return ProviderError(f"Provider request failed ({status_code})", "request", status_code)


def classify_exception(exc: Exception) -> ProviderError:
    name = exc.__class__.__name__.lower()
    if "timeout" in name or "connect" in name:
        return ProviderError("Could not connect to the provider", "connection")
    return ProviderError("Provider request failed", "unknown")
