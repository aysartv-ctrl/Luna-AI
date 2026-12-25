"""Application configuration loaded from environment variables."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Luna AI"
    app_env: str = "development"
    debug: bool = False

    database_url: str = Field(default=f"sqlite:///{ROOT_DIR / 'data' / 'luna.db'}")
    data_dir: Path = Field(default=ROOT_DIR / "data")
    upload_dir: Path = Field(default=ROOT_DIR / "data" / "uploads")
    static_dir: Path = Field(default=ROOT_DIR / "frontend" / "dist")

    luna_api_key: str | None = None
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8000"

    openai_api_key: str | None = None
    anthropic_api_key: str | None = None
    google_api_key: str | None = None
    xai_api_key: str | None = None
    ollama_base_url: str = "http://127.0.0.1:11434"
    openai_compatible_base_url: str | None = None
    openai_compatible_api_key: str | None = None

    max_upload_bytes: int = 5 * 1024 * 1024
    max_message_chars: int = 32_000
    max_attachment_context_chars: int = 12_000
    stream_delay_ms: int = 12
    request_timeout_seconds: float = 60.0

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

    @property
    def auth_required(self) -> bool:
        return bool(self.luna_api_key)


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    return settings
