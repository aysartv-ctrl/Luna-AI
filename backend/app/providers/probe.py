"""Connection tests and model availability checks."""

from __future__ import annotations

from typing import Any

import httpx
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.config import Settings
from app.pricing import catalog_models
from app.providers.catalog import PROVIDER_META, resolve_provider
from app.providers.errors import classify_exception, classify_status
from app.providers.ssrf import assert_ollama_loopback


def _timeout(settings: Settings) -> float:
    return float(settings.provider_test_timeout_seconds or 5.0)


async def test_provider_connection(
    db: Session,
    settings: Settings,
    provider: str,
    api_key: str | None = None,
    base_url: str | None = None,
    model: str | None = None,
) -> dict[str, Any]:
    if provider not in PROVIDER_META:
        raise HTTPException(status_code=404, detail="Unknown provider")
    if provider == "demo":
        return {
            "ok": True,
            "provider": "demo",
            "mode": "demo",
            "detail": "Demo Mode is local and does not call an external API.",
            "models": ["luna-demo"],
        }

    resolved = resolve_provider(db, settings, provider, model)
    key = (api_key or resolved.api_key or "").strip() or None
    url = (base_url or resolved.base_url or "").strip() or None
    timeout = _timeout(settings)

    try:
        if provider == "openai":
            if not key:
                return {"ok": False, "provider": provider, "kind": "auth", "detail": "OpenAI API key is not configured"}
            models = await _get_json("https://api.openai.com/v1/models", {"Authorization": f"Bearer {key}"}, timeout)
            ids = [item.get("id") for item in models.get("data", []) if item.get("id")]
            return {"ok": True, "provider": provider, "mode": "live", "models": ids[:50], "detail": "OpenAI reachable"}
        if provider == "groq":
            if not key:
                return {"ok": False, "provider": provider, "kind": "auth", "detail": "Groq API key is not configured"}
            models = await _get_json(
                "https://api.groq.com/openai/v1/models",
                {"Authorization": f"Bearer {key}"},
                timeout,
            )
            ids = [item.get("id") for item in models.get("data", []) if item.get("id")]
            return {"ok": True, "provider": provider, "mode": "live", "models": ids[:50], "detail": "Groq reachable"}
        if provider == "anthropic":
            if not key:
                return {"ok": False, "provider": provider, "kind": "auth", "detail": "Anthropic API key is not configured"}
            models = await _get_json(
                "https://api.anthropic.com/v1/models",
                {"x-api-key": key, "anthropic-version": "2023-06-01"},
                timeout,
            )
            ids = [item.get("id") for item in models.get("data", []) if item.get("id")]
            return {"ok": True, "provider": provider, "mode": "live", "models": ids[:50], "detail": "Anthropic reachable"}
        if provider == "ollama":
            target = assert_ollama_loopback(url or settings.ollama_base_url)
            models = await _get_json(f"{target}/api/tags", {}, timeout)
            ids = [item.get("name") for item in models.get("models", []) if item.get("name")]
            return {"ok": True, "provider": provider, "mode": "live", "models": ids, "detail": "Ollama reachable"}
        if provider in {"gemini", "grok", "openai_compatible"}:
            return {
                "ok": bool(resolved.configured),
                "provider": provider,
                "mode": "live" if resolved.configured else "demo",
                "detail": "Configured" if resolved.configured else "Not configured",
                "models": catalog_models(provider) or PROVIDER_META[provider]["models"],
            }
    except HTTPException:
        raise
    except httpx.HTTPStatusError as exc:
        error = classify_status(exc.response.status_code, exc.response.text[:400])
        return {"ok": False, "provider": provider, "kind": error.kind, "detail": str(error), "status_code": error.status_code}
    except Exception as exc:  # noqa: BLE001
        error = classify_exception(exc)
        return {"ok": False, "provider": provider, "kind": error.kind, "detail": str(error)}

    return {"ok": False, "provider": provider, "detail": "Unsupported provider"}


async def list_available_models(db: Session, settings: Settings, provider: str | None = None) -> dict[str, Any]:
    names = [provider] if provider else list(PROVIDER_META)
    payload: dict[str, Any] = {"providers": {}}
    for name in names:
        if name not in PROVIDER_META:
            raise HTTPException(status_code=404, detail="Unknown provider")
        resolved = resolve_provider(db, settings, name)
        catalog = catalog_models(name) or PROVIDER_META[name]["models"]
        live: list[str] = []
        source = "catalog"
        if name == "demo":
            live = ["luna-demo"]
            source = "local"
        elif resolved.configured:
            try:
                probe = await test_provider_connection(db, settings, name)
                if probe.get("ok") and probe.get("models"):
                    live = list(probe["models"])
                    source = "live"
            except HTTPException:
                live = []
        payload["providers"][name] = {
            "configured": resolved.configured,
            "catalog": catalog,
            "available": live or catalog,
            "source": source if live else "catalog",
        }
    return payload


async def _get_json(url: str, headers: dict[str, str], timeout: float) -> dict[str, Any]:
    async with httpx.AsyncClient(timeout=timeout) as client:
        response = await client.get(url, headers=headers)
        if response.status_code >= 400:
            raise httpx.HTTPStatusError("provider error", request=response.request, response=response)
        data = response.json()
        return data if isinstance(data, dict) else {}
