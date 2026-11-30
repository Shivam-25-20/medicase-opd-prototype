"""Application settings loaded from environment variables."""

from functools import lru_cache
import secrets
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


PLACEHOLDER_SECRET = "replace-with-a-cryptographically-random-64-char-hex-secret"


class Settings(BaseSettings):
    """Typed configuration for the MediCase backend."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    APP_NAME: str = "MediCase"
    APP_ENV: Literal["development", "testing", "production"] = "development"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"

    DATABASE_URL: str = "sqlite:///./medicase_dev.db"

    CORS_ORIGINS: str | list[str] = "http://localhost:5173,http://127.0.0.1:5173"

    SECRET_KEY: str = Field(default_factory=lambda: secrets.token_hex(32))
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    COOKIE_SECURE: bool = False
    COOKIE_SAMESITE: Literal["lax", "strict", "none"] = "lax"
    CSRF_COOKIE_NAME: str = "medicase_csrf"

    UPLOAD_DIR: str = "./storage/uploads"
    MAX_UPLOAD_SIZE_MB: int = 10
    MAX_PDF_PAGES: int = 15

    VISIT_CODE_TTL_MINUTES: int = 10
    KIOSK_INACTIVITY_TIMEOUT_SECONDS: int = 90
    KIOSK_WARNING_SECONDS: int = 15
    PUBLIC_QUEUE_REFRESH_SECONDS: int = 15

    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            origins = [item.strip() for item in value.split(",") if item.strip()]
        elif isinstance(value, list):
            origins = [str(item).strip() for item in value if str(item).strip()]
        else:
            raise ValueError("CORS_ORIGINS must be a comma-separated string or list.")

        if "*" in origins:
            raise ValueError("Wildcard '*' CORS origin is disallowed when credentials are enabled.")
        return origins

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        if value.startswith("postgres://"):
            return value.replace("postgres://", "postgresql+psycopg://", 1)
        if value.startswith("postgresql://"):
            return value.replace("postgresql://", "postgresql+psycopg://", 1)
        return value

    @model_validator(mode="after")
    def validate_security_settings(self) -> "Settings":
        if self.COOKIE_SAMESITE == "none" and not self.COOKIE_SECURE:
            raise ValueError("COOKIE_SAMESITE='none' requires COOKIE_SECURE=True.")
        if self.APP_ENV == "production":
            if not self.SECRET_KEY or self.SECRET_KEY == PLACEHOLDER_SECRET or len(self.SECRET_KEY) < 32:
                raise ValueError(
                    "In production, SECRET_KEY must be explicitly set to at least 32 non-placeholder characters."
                )
            if not self.COOKIE_SECURE:
                raise ValueError("In production, COOKIE_SECURE must be True.")
        elif self.SECRET_KEY == PLACEHOLDER_SECRET:
            # Never reuse the checked-in placeholder literal at runtime even in development.
            self.SECRET_KEY = secrets.token_hex(32)
        return self

    @property
    def is_sqlite(self) -> bool:
        return self.DATABASE_URL.startswith("sqlite")

    @property
    def ai_enabled(self) -> bool:
        return bool(self.GEMINI_API_KEY and self.GEMINI_API_KEY.strip())

    @property
    def max_upload_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
