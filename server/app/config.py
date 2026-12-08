from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    app_name: str = "BazaX"
    app_version: str = "1.0.0"
    debug: bool = False

    database_url: str = "postgresql+asyncpg://bazax:bazax@localhost:5432/bazax"
    db_echo: bool = False
    db_pool_size: int = 5
    db_max_overflow: int = 10

    jwt_secret: str = "bazax-dev-secret-change-me"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 720

    panel_user: str = "admin"
    panel_password: str = "bazax"

    discord_webhook_url: str | None = None
    discord_events: bool = True

    stage_dir: Path = Path("./_stage")
    max_upload_mb: int = 256

    agent_offline_after: int = 90
    task_timeout: int = 180

    @field_validator("database_url")
    @classmethod
    def _normalize_db_url(cls, value: str) -> str:
        if value.startswith("postgres://"):
            value = "postgresql+asyncpg://" + value[len("postgres://") :]
        elif value.startswith("postgresql://"):
            value = "postgresql+asyncpg://" + value[len("postgresql://") :]
        value = value.replace("?sslmode=require", "").replace("&sslmode=require", "")
        return value

    @property
    def stage_path(self) -> Path:
        self.stage_dir.mkdir(parents=True, exist_ok=True)
        return self.stage_dir.resolve()


@lru_cache
def get_settings() -> Settings:
    return Settings()
