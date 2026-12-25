"""Lightweight SQLite migrations for Phase 1 databases."""

from __future__ import annotations

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine

from app.crypto import encrypt_secret, is_encrypted


COLUMN_MIGRATIONS: dict[str, list[tuple[str, str]]] = {
    "conversations": [
        ("folder_id", "INTEGER"),
        ("summary", "TEXT DEFAULT ''"),
        ("summary_tokens", "INTEGER DEFAULT 0"),
    ],
    "memories": [
        ("category", "VARCHAR(40) DEFAULT 'general'"),
        ("fingerprint", "VARCHAR(64) DEFAULT ''"),
    ],
    "personality": [
        ("fallback_providers", "TEXT DEFAULT 'demo'"),
        ("context_token_limit", "INTEGER DEFAULT 6000"),
        ("memory_retention_days", "INTEGER DEFAULT 0"),
        ("currency", "VARCHAR(8) DEFAULT 'XCD'"),
        ("base_currency", "VARCHAR(8) DEFAULT 'XCD'"),
        ("fx_mode", "VARCHAR(32) DEFAULT 'FIXED_PEG'"),
        ("usd_to_xcd_peg", "FLOAT DEFAULT 2.70"),
        ("usd_to_xcd_buy", "FLOAT DEFAULT 2.67"),
        ("usd_to_xcd_sell", "FLOAT DEFAULT 2.7169"),
        ("daily_spend_limit_usd", "FLOAT DEFAULT 0"),
        ("monthly_spend_limit_usd", "FLOAT DEFAULT 0"),
        ("agent_max_steps", "INTEGER DEFAULT 8"),
        ("agent_timeout_seconds", "INTEGER DEFAULT 120"),
        ("agent_max_concurrent", "INTEGER DEFAULT 2"),
    ],
    "agent_tasks": [
        ("max_steps", "INTEGER DEFAULT 8"),
        ("current_step", "INTEGER DEFAULT 0"),
        ("parent_id", "INTEGER"),
        ("checkpoint_json", "TEXT DEFAULT '{}'"),
        ("interrupted", "BOOLEAN DEFAULT 0"),
        ("timeout_seconds", "INTEGER DEFAULT 120"),
        ("pause_requested", "BOOLEAN DEFAULT 0"),
        ("cancel_requested", "BOOLEAN DEFAULT 0"),
        ("workspace_path", "VARCHAR(400) DEFAULT ''"),
        ("started_at", "DATETIME"),
    ],
    "customers": [
        ("account_code", "VARCHAR(40) DEFAULT ''"),
        ("currency", "VARCHAR(8) DEFAULT 'XCD'"),
        ("store_credit", "FLOAT DEFAULT 0"),
    ],
    "invoices": [
        ("due_date", "VARCHAR(20)"),
        ("issued_on", "VARCHAR(20)"),
        ("amount_paid", "FLOAT DEFAULT 0"),
    ],
    "transactions": [
        ("currency", "VARCHAR(8) DEFAULT 'XCD'"),
    ],
}


def _existing_columns(engine: Engine, table: str) -> set[str]:
    inspector = inspect(engine)
    if table not in inspector.get_table_names():
        return set()
    return {column["name"] for column in inspector.get_columns(table)}


def migrate_schema(engine: Engine) -> None:
    with engine.begin() as connection:
        for table, columns in COLUMN_MIGRATIONS.items():
            existing = _existing_columns(engine, table)
            if not existing:
                continue
            for name, ddl in columns:
                if name not in existing:
                    connection.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}"))


def migrate_plaintext_keys(engine: Engine) -> int:
    inspector = inspect(engine)
    if "provider_configs" not in inspector.get_table_names():
        return 0
    updated = 0
    with engine.begin() as connection:
        rows = connection.execute(text("SELECT id, api_key FROM provider_configs")).mappings().all()
        for row in rows:
            api_key = row["api_key"]
            if api_key and not is_encrypted(api_key):
                connection.execute(
                    text("UPDATE provider_configs SET api_key = :api_key WHERE id = :id"),
                    {"api_key": encrypt_secret(api_key), "id": row["id"]},
                )
                updated += 1
    return updated
