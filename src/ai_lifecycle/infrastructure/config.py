from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "AI Lifecycle Framework"
    app_env: str = "development"
    log_level: str = "INFO"
    artifact_root: Path = Path("var/artifacts")
    database_url: str | None = None

    # Authentication & Web App settings (default preserves P0 gateway_headers mode)
    auth_mode: Literal["gateway_headers", "jwt"] = "gateway_headers"
    auth_jwt_secret: str | None = None
    auth_token_ttl_minutes: int = 480
    auth_cookie_name: str = "ailf_access_token"
    auth_cookie_secure: bool = False

    # Upload & Background Worker settings
    max_dataset_upload_bytes: int = 50 * 1024 * 1024
    worker_poll_interval_seconds: float = 1.0


@lru_cache
def get_settings() -> Settings:
    return Settings()
