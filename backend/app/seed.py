"""Seed default personality, providers, and agent permissions."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models import AgentPermission, Personality, ProviderConfig


PROVIDERS = [
    ("demo", "luna-demo", None),
    ("openai", "gpt-6.2-sol", None),
    ("anthropic", "claude-sonnet-5-6", None),
    ("groq", "openai/gpt-oss-20b", "https://api.groq.com/openai/v1"),
    ("gemini", "gemini-helium", None),
    ("grok", "grok-4.5", "https://api.x.ai/v1"),
    ("ollama", "qwen3.5:9b", "http://127.0.0.1:11434"),
    ("openai_compatible", "custom", None),
]

AGENT_TYPES = [
    "research",
    "coding",
    "planning",
    "business_analysis",
    "task_execution",
    "data_analysis",
    "debugging",
    "quality_assurance",
]


def seed_defaults(db: Session) -> None:
    if db.query(Personality).first() is None:
        db.add(Personality())

    existing_providers = {row.provider for row in db.query(ProviderConfig).all()}
    for provider, model, base_url in PROVIDERS:
        if provider not in existing_providers:
            db.add(
                ProviderConfig(
                    provider=provider,
                    default_model=model,
                    base_url=base_url,
                    enabled=True,
                )
            )

    existing_agents = {row.agent_type for row in db.query(AgentPermission).all()}
    for agent_type in AGENT_TYPES:
        if agent_type not in existing_agents:
            db.add(
                AgentPermission(
                    agent_type=agent_type,
                    can_read=True,
                    can_write=agent_type in {"planning", "task_execution", "quality_assurance"},
                    can_delete=False,
                    can_network=False,
                    can_execute=False,
                    require_approval_for_sensitive=True,
                )
            )
    db.commit()
