"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
import sys
from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


def bundle_root() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parents[2]


ROOT_DIR = bundle_root()


def default_data_dir() -> Path:
    override = os.environ.get("LUNA_DATA_DIR") or os.environ.get("DATA_DIR")
    if override:
        return Path(override).expanduser()
    if getattr(sys, "frozen", False):
        if sys.platform == "win32":
            base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
            return base / "LunaAI"
        if sys.platform == "darwin":
            return Path.home() / "Library" / "Application Support" / "LunaAI"
        xdg = os.environ.get("XDG_DATA_HOME")
        return Path(xdg).expanduser() / "luna-ai" if xdg else Path.home() / ".local" / "share" / "luna-ai"
    return Path(__file__).resolve().parents[2] / "data"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(Path(__file__).resolve().parents[2] / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Luna AI"
    app_env: str = "development"
    debug: bool = False

    database_url: str = Field(default="")
    data_dir: Path = Field(default_factory=default_data_dir)
    upload_dir: Path = Field(default_factory=lambda: default_data_dir() / "uploads")
    static_dir: Path = Field(default_factory=lambda: bundle_root() / "frontend" / "dist")

    luna_api_key: str | None = None
    luna_encryption_key: str | None = None
    luna_auth_required: bool = False
    session_ttl_hours: int = 24
    rate_limit_per_minute: int = 180
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8000"
    workspace_root: Path = Field(default_factory=lambda: Path(__file__).resolve().parents[2])
    allow_agent_file_writes: bool = False
    luna_agent_worker: bool = True
    luna_desktop: bool = False

    openai_api_key: str | None = None
    anthropic_api_key: str | None = None
    groq_api_key: str | None = None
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
    provider_test_timeout_seconds: float = 5.0
    daily_spend_limit_usd: float = 0.0
    monthly_spend_limit_usd: float = 0.0
    agent_max_steps: int = 8
    agent_timeout_seconds: int = 120
    agent_max_concurrent: int = 2

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

    @property
    def auth_required(self) -> bool:
        return bool(self.luna_api_key) or self.luna_auth_required


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    data_dir = default_data_dir() if not os.environ.get("DATA_DIR") and os.environ.get("LUNA_DATA_DIR") else settings.data_dir
    if os.environ.get("LUNA_DATA_DIR"):
        data_dir = Path(os.environ["LUNA_DATA_DIR"]).expanduser()
    settings.data_dir = Path(data_dir)
    if not os.environ.get("UPLOAD_DIR"):
        settings.upload_dir = settings.data_dir / "uploads"
    if os.environ.get("DATABASE_URL"):
        settings.database_url = os.environ["DATABASE_URL"]
    elif os.environ.get("LUNA_DATA_DIR") or not settings.database_url or settings.database_url.startswith("sqlite:///"):
        if not os.environ.get("DATABASE_URL"):
            settings.database_url = f"sqlite:///{settings.data_dir / 'luna.db'}"
    frozen_static = bundle_root() / "frontend" / "dist"
    if frozen_static.exists():
        settings.static_dir = frozen_static
    if getattr(sys, "frozen", False):
        settings.workspace_root = settings.data_dir / "workspace"
        settings.luna_desktop = True
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    settings.workspace_root.mkdir(parents=True, exist_ok=True)
    return settings
