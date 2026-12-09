import os
import secrets
from typing import List, Union
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, field_validator, model_validator

PLACEHOLDER_JWT_SECRET = "replace-with-random-64-char-hex-secret-do-not-use-in-production"


class Settings(BaseSettings):
    ENVIRONMENT: str = Field(default="development")
    PORT: int = Field(default=8000)
    HOST: str = Field(default="0.0.0.0")

    # Allow comma-separated string or list
    CORS_ORIGINS: Union[str, List[str]] = Field(
        default=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000"]
    )

    # Database URL (Local SQLite by default; supports Supabase PostgreSQL URLs)
    DATABASE_URL: str = Field(default="sqlite:///./backend/data/medicare_integrated.db")

    # Uploads Storage
    UPLOAD_DIR: str = Field(default="./backend/uploads")
    MAX_UPLOAD_SIZE_BYTES: int = Field(default=10 * 1024 * 1024)  # 10MB

    # Gemini AI configuration
    GEMINI_API_KEY: str = Field(default="")
    GEMINI_MODEL: str = Field(default="gemini-2.5-flash")

    # Authentication & Kiosk Token Settings
    JWT_SECRET_KEY: str = Field(default_factory=lambda: secrets.token_hex(32))
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=60)
    KIOSK_CODE_TTL_MINUTES: int = Field(default=30)

    # Local dev demo seed password (never used in production)
    SEED_DEMO_PASSWORD: str = Field(default="")

    # Legacy alias kept only for compatibility
    DEMO_SECRET_KEY: str = Field(
        default="demo-evaluation-only-insecure-key-do-not-use-in-production"
    )

    @field_validator("CORS_ORIGINS")
    @classmethod
    def assemble_cors_origins(cls, v):
        if isinstance(v, str):
            return [i.strip() for i in v.split(",") if i.strip()]
        elif isinstance(v, (list, tuple)):
            return [str(i).strip() for i in v if str(i).strip()]
        return ["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000"]

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def normalize_database_url(cls, v):
        if isinstance(v, str):
            val = v.strip()
            if val.startswith("postgres://"):
                return val.replace("postgres://", "postgresql+psycopg://", 1)
            if val.startswith("postgresql://"):
                return val.replace("postgresql://", "postgresql+psycopg://", 1)
            return val
        return v

    @model_validator(mode="after")
    def validate_security_settings(self) -> "Settings":
        if self.ENVIRONMENT == "production":
            if (
                not self.JWT_SECRET_KEY
                or self.JWT_SECRET_KEY == PLACEHOLDER_JWT_SECRET
                or len(self.JWT_SECRET_KEY) < 32
            ):
                raise ValueError(
                    "In production, JWT_SECRET_KEY must be explicitly set to at least 32 non-placeholder characters."
                )
        elif self.JWT_SECRET_KEY == PLACEHOLDER_JWT_SECRET:
            self.JWT_SECRET_KEY = secrets.token_hex(32)
        return self

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()

# Ensure directories exist
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
if settings.DATABASE_URL.startswith("sqlite"):
    db_path = settings.DATABASE_URL.replace("sqlite:///", "")
    if db_path and not db_path.startswith(":"):
        db_dir = os.path.dirname(db_path)
        if db_dir:
            os.makedirs(db_dir, exist_ok=True)
