"""Provider metadata and credential resolution."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.config import Settings
from app.models import ProviderConfig
from app.crypto import decrypt_secret
from app.security import mask_secret


PROVIDER_META = {
    "demo": {
        "display_name": "Demo Mode",
        "models": ["luna-demo"],
        "official_docs": "Local simulated responses. No external API is called.",
        "env_key": None,
    },
    "openai": {
        "display_name": "OpenAI",
        "models": ["gpt-4o-mini", "gpt-4o", "gpt-4.1-mini", "gpt-4.1"],
        "official_docs": "https://platform.openai.com/docs/api-reference/chat",
        "env_key": "openai_api_key",
    },
    "anthropic": {
        "display_name": "Anthropic",
        "models": ["claude-3-5-haiku-latest", "claude-3-5-sonnet-latest", "claude-3-7-sonnet-latest"],
        "official_docs": "https://docs.anthropic.com/en/api/messages",
        "env_key": "anthropic_api_key",
    },
    "gemini": {
        "display_name": "Google Gemini",
        "models": ["gemini-2.0-flash", "gemini-1.5-flash", "gemini-1.5-pro"],
        "official_docs": "https://ai.google.dev/api/generate-content",
        "env_key": "google_api_key",
    },
    "grok": {
        "display_name": "xAI Grok",
        "models": ["grok-2-latest", "grok-2", "grok-beta"],
        "official_docs": "https://docs.x.ai/docs/api-reference",
        "env_key": "xai_api_key",
    },
    "ollama": {
        "display_name": "Ollama",
        "models": ["llama3.2", "llama3.1", "mistral", "qwen2.5"],
        "official_docs": "https://github.com/ollama/ollama/blob/main/docs/api.md",
        "env_key": None,
    },
    "openai_compatible": {
        "display_name": "OpenAI-compatible",
        "models": ["gpt-4o-mini", "custom"],
        "official_docs": "Any server that implements the OpenAI Chat Completions API.",
        "env_key": "openai_compatible_api_key",
    },
}


@dataclass
class ResolvedProvider:
    provider: str
    api_key: str | None
    base_url: str | None
    model: str
    enabled: bool
    configured: bool


def get_config_row(db: Session, provider: str) -> ProviderConfig | None:
    return db.query(ProviderConfig).filter(ProviderConfig.provider == provider).first()


def resolve_provider(db: Session, settings: Settings, provider: str, model: str | None = None) -> ResolvedProvider:
    if provider not in PROVIDER_META:
        provider = "demo"
    row = get_config_row(db, provider)
    meta = PROVIDER_META[provider]
    env_key_name = meta["env_key"]
    env_key = getattr(settings, env_key_name) if env_key_name else None
    stored_key = decrypt_secret(row.api_key) if row and row.api_key else None
    api_key = stored_key or env_key
    base_url = row.base_url if row and row.base_url else None
    if provider == "ollama" and not base_url:
        base_url = settings.ollama_base_url
    if provider == "openai_compatible" and not base_url:
        base_url = settings.openai_compatible_base_url
    if provider == "grok" and not base_url:
        base_url = "https://api.x.ai/v1"
    chosen_model = model or (row.default_model if row and row.default_model else None) or meta["models"][0]
    enabled = True if row is None else row.enabled
    if provider == "demo":
        configured = True
    elif provider == "ollama":
        configured = bool(base_url)
    elif provider == "openai_compatible":
        configured = bool(base_url)
    else:
        configured = bool(api_key)
    return ResolvedProvider(
        provider=provider,
        api_key=api_key,
        base_url=base_url,
        model=chosen_model,
        enabled=enabled,
        configured=configured,
    )


def list_providers(db: Session, settings: Settings) -> list[dict]:
    items = []
    for provider, meta in PROVIDER_META.items():
        resolved = resolve_provider(db, settings, provider)
        items.append(
            {
                "provider": provider,
                "display_name": meta["display_name"],
                "enabled": resolved.enabled,
                "configured": resolved.configured,
                "api_key_masked": mask_secret(resolved.api_key) if provider != "demo" else None,
                "base_url": resolved.base_url,
                "default_model": resolved.model,
                "models": meta["models"],
                "official_docs": meta["official_docs"],
            }
        )
    return items


def any_real_provider_configured(db: Session, settings: Settings) -> bool:
    for provider in PROVIDER_META:
        if provider == "demo":
            continue
        resolved = resolve_provider(db, settings, provider)
        if resolved.configured and resolved.enabled and provider != "ollama":
            return True
        if provider == "ollama" and resolved.enabled:
            # Ollama is local and optional; demo remains available either way.
            continue
    return False
