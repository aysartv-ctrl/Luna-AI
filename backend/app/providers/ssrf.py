"""SSRF guards for user-supplied provider URLs."""

from __future__ import annotations

import ipaddress
from urllib.parse import urlparse

from fastapi import HTTPException


LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1"}


def assert_ollama_loopback(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        raise HTTPException(status_code=400, detail="Ollama URL must use http or https")
    host = (parsed.hostname or "").strip().lower()
    if not host:
        raise HTTPException(status_code=400, detail="Ollama URL is missing a host")
    if host in LOOPBACK_HOSTS:
        return url.rstrip("/")
    try:
        address = ipaddress.ip_address(host)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail="Ollama connection tests only allow loopback hosts (localhost or 127.0.0.1)",
        ) from exc
    if not address.is_loopback:
        raise HTTPException(
            status_code=400,
            detail="Ollama connection tests only allow loopback hosts (localhost or 127.0.0.1)",
        )
    return url.rstrip("/")
