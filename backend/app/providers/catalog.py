"""Provider metadata and credential resolution."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.config import Settings
from app.models import ProviderConfig
from app.crypto import decrypt_secret
from app.pricing import catalog_models, default_model_for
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
        "models": catalog_models("openai"),
        "official_docs": "https://developers.openai.com/api/docs/pricing",
        "env_key": "openai_api_key",
    },
    "anthropic": {
        "display_name": "Anthropic",
        "models": catalog_models("anthropic"),
        "official_docs": "https://platform.claude.com/docs/en/about-claude/pricing",
        "env_key": "anthropic_api_key",
    },
    "gemini": {
        "display_name": "Google Gemini",
        "models": catalog_models("gemini"),
        "official_docs": "https://ai.google.dev/gemini-api/docs/pricing",
        "env_key": "google_api_key",
    },
    "grok": {
        "display_name": "xAI Grok",
        "models": catalog_models("grok"),
        "official_docs": "https://docs.grok.com/developers/pricing",
        "env_key": "xai_api_key",
    },
    "groq": {
        "display_name": "Groq",
        "models": catalog_models("groq") or ["openai/gpt-oss-20b", "openai/gpt-oss-120b"],
        "official_docs": "https://console.groq.com/docs/api-reference",
        "env_key": "groq_api_key",
    },
    "ollama": {
        "display_name": "Ollama",
        "models": catalog_models("ollama"),
        "official_docs": "https://ollama.com/library",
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
    if provider == "groq" and not base_url:
        base_url = "https://api.groq.com/openai/v1"
    chosen_model = model or (row.default_model if row and row.default_model else None) or default_model_for(provider) or meta["models"][0]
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
