"""
Application configuration via pydantic-settings.

Loads from .env or environment variables. All settings have sensible defaults
so the app can boot for local development without a populated .env file.
"""

from __future__ import annotations

from functools import lru_cache
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Anthropic / model
    ANTHROPIC_API_KEY: str = Field(default="", description="Anthropic API key")
    MODEL: str = Field(default="claude-sonnet-4-6", description="Anthropic model id")
    MAX_TOKENS: int = Field(default=4096, ge=256, le=16384)

    # Storage
    DATABASE_URL: str = Field(
        default="sqlite:///./resume_generator.db",
        description="SQLite path or URL. Local file by default.",
    )

    # Logging
    LOG_LEVEL: str = Field(default="INFO")

    # CORS — comma-separated list in env
    CORS_ORIGINS: List[str] = Field(default_factory=lambda: ["*"])

    # Rate limiting
    RATE_LIMIT_PER_MINUTE: int = Field(default=60, ge=1, le=10000)

    # App metadata
    APP_VERSION: str = Field(default="2.0.0")

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def _split_cors(cls, v):
        if isinstance(v, str):
            v = v.strip()
            if not v:
                return ["*"]
            return [item.strip() for item in v.split(",") if item.strip()]
        return v

    @field_validator("LOG_LEVEL")
    @classmethod
    def _upper_log_level(cls, v: str) -> str:
        return v.upper()

    @property
    def sqlite_path(self) -> str:
        """Extract a usable filesystem path from DATABASE_URL for sqlite3 stdlib."""
        url = self.DATABASE_URL
        if url.startswith("sqlite:///"):
            return url.replace("sqlite:///", "", 1)
        if url.startswith("sqlite://"):
            return url.replace("sqlite://", "", 1)
        return url


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Cached settings accessor."""
    return Settings()


settings = get_settings()
