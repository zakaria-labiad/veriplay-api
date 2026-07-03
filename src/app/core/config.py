from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"), env_file_encoding="utf-8", extra="ignore"
    )

    app_name: str = "VeriPlay Attendance"
    environment: str = "development"
    api_prefix: str = "/api/v0"
    database_url: str = Field(default="sqlite+aiosqlite:///db/veriplay-mvc")
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])
    jwt_private_key: str
    jwt_public_key: str
    access_token_minutes: int = 15
    refresh_token_days: int = 30
    upload_dir: Path = Path("upload")
    legacy_attendance_media_dir: Path = Path("storage/attendance")
    max_upload_bytes: int = Field(default=10 * 1024 * 1024, ge=1)


@lru_cache
def get_settings() -> Settings:
    return Settings()
