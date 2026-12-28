import logging
import os
from pathlib import Path
from typing import List, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, field_validator, model_validator

BACKEND_DIR = Path(__file__).resolve().parents[2]
if (BACKEND_DIR.parent / "backend").is_dir() and BACKEND_DIR.name == "backend":
    REPO_ROOT = BACKEND_DIR.parent
else:
    REPO_ROOT = BACKEND_DIR
IS_VERCEL = bool(os.environ.get("VERCEL") or os.environ.get("VERCEL_ENV"))


class Settings(BaseSettings):
    APP_NAME: str = "FarmBridge AI"
    APP_ENV: str = "development"
    SECRET_KEY: str = "replace-with-a-secure-random-secret-krishi-mitra-2026"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # Groq API Configuration
    GROQ_API_KEY: Optional[str] = Field(default=None)
    GROQ_MODEL: str = Field(default="llama-3.3-70b-versatile")
    GROQ_BASE_URL: str = Field(default="https://api.groq.com/openai/v1")
    GROQ_REQUEST_TIMEOUT: float = 30.0

    # Embeddings & Knowledge Base Storage (resolved relative to REPO_ROOT for CWD safety)
    EMBEDDING_PROVIDER: str = Field(default="local")
    EMBEDDING_MODEL_NAME: str = Field(default="BAAI/bge-small-en-v1.5")
    EMBEDDING_DIMENSION: int = 384
    KNOWLEDGE_STORAGE_PATH: str = Field(default=str(BACKEND_DIR / "data" / "knowledge_storage"))
    ML_ARTIFACTS_PATH: str = Field(default=str(BACKEND_DIR / "ml" / "artifacts"))
    UPLOADS_PATH: str = Field(default="/tmp/uploads" if IS_VERCEL else str(REPO_ROOT / "uploads"))
    MAX_UPLOAD_BYTES: int = Field(default=10 * 1024 * 1024)

    # URLs & CORS
    FRONTEND_URL: str = "http://localhost:5173"
    BACKEND_URL: str = "http://localhost:8000"
    CORS_ORIGINS: Optional[str] = Field(default=None)

    # Database (supports either DATABASE_URL or NEON_DATABASE_URL)
    DATABASE_URL: str = Field(default=f"sqlite:///{REPO_ROOT / 'krishi_mitra.db'}")
    NEON_DATABASE_URL: Optional[str] = Field(default=None)
    RATE_LIMIT_ENABLED: bool = Field(default=True)

    # Optional integrations
    WEATHER_API_KEY: Optional[str] = None
    MARKET_DATA_API_KEY: Optional[str] = None
    SPEECH_TO_TEXT_API_KEY: Optional[str] = None
    TEXT_TO_SPEECH_API_KEY: Optional[str] = None
    OCR_API_KEY: Optional[str] = None
    MAPS_API_KEY: Optional[str] = None

    # Supported Languages
    SUPPORTED_LANGUAGES: List[str] = ["kn", "en", "hi"]
    DEFAULT_LANGUAGE: str = "kn"

    @field_validator("KNOWLEDGE_STORAGE_PATH", "ML_ARTIFACTS_PATH", "UPLOADS_PATH", mode="before")
    @classmethod
    def _resolve_repo_relative_path(cls, value: str) -> str:
        path = Path(value)
        if not path.is_absolute():
            if REPO_ROOT == BACKEND_DIR and value.startswith("backend/"):
                return str((BACKEND_DIR / value.removeprefix("backend/")).resolve())
            return str((REPO_ROOT / path).resolve())
        return str(path)

    @field_validator("DATABASE_URL", "NEON_DATABASE_URL", mode="before")
    @classmethod
    def _normalize_database_url(cls, value: Optional[str]) -> Optional[str]:
        if not isinstance(value, str):
            return value
        value = value.strip()
        if not value:
            return None
        if value.startswith("postgres://"):
            return "postgresql://" + value.removeprefix("postgres://")
        if value.startswith("sqlite:///./"):
            rel_part = value.removeprefix("sqlite:///./")
            return f"sqlite:///{(REPO_ROOT / rel_part).resolve()}"
        return value

    @model_validator(mode="after")
    def _apply_neon_and_security_defaults(self):
        default_sqlite = f"sqlite:///{REPO_ROOT / 'krishi_mitra.db'}"
        if self.NEON_DATABASE_URL and (not self.DATABASE_URL or self.DATABASE_URL == default_sqlite):
            self.DATABASE_URL = self.NEON_DATABASE_URL
        if (
            self.SECRET_KEY == "replace-with-a-secure-random-secret-krishi-mitra-2026"
            and (self.APP_ENV or "").strip().lower() == "production"
        ):
            logging.getLogger("krishi_mitra.config").warning(
                "Default SECRET_KEY detected in production; configure SECRET_KEY environment variable."
            )
        return self

    model_config = SettingsConfigDict(
        env_file=str(REPO_ROOT / ".env"),
        extra="ignore",
    )


settings = Settings()
