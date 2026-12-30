"""Application configuration loaded from environment variables."""

from functools import lru_cache
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent

# Load .env from project root or backend directory if present.
load_dotenv(ROOT_DIR / ".env")
load_dotenv(BASE_DIR / ".env")


class Settings:
    """Runtime settings for agentDOOM backend."""

    APP_NAME: str = os.getenv("APP_NAME", "agentDOOM API")
    APP_VERSION: str = os.getenv("APP_VERSION", "1.0.0")
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")

    # PostgreSQL primary, SQLite fallback for local development
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{(BASE_DIR / 'agentdoom.db').as_posix()}",
    )

    # JWT Security
    JWT_SECRET_KEY: str = os.getenv(
        "JWT_SECRET_KEY",
        "dev-insecure-secret-change-in-production-agentdoom-2026",
    )
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(
        os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440")
    )

    # AI Engine (loaded strictly from environment; never hardcoded)
    GEMINI_API_KEY: str | None = os.getenv("GEMINI_API_KEY")
    GEMINI_MODEL_ID: str = os.getenv("GEMINI_MODEL_ID", "gemini-2.5-flash")

    @property
    def is_gemini_configured(self) -> bool:
        """Return True when GEMINI_API_KEY is present and non-empty."""
        return bool(self.GEMINI_API_KEY and self.GEMINI_API_KEY.strip())

    # File Uploads
    UPLOAD_DIR: Path = Path(
        os.getenv("UPLOAD_DIR", str(BASE_DIR / "uploads"))
    )
    MAX_UPLOAD_SIZE_BYTES: int = int(
        os.getenv("MAX_UPLOAD_SIZE_BYTES", str(5 * 1024 * 1024))
    )  # 5 MB default

    # Company Verification Business Rule (BR-02)
    LICENSE_MIN_VALIDITY_MONTHS: int = int(
        os.getenv("LICENSE_MIN_VALIDITY_MONTHS", "18")
    )

    # CORS
    CORS_ORIGINS: list[str] = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS",
            "http://localhost:3000,http://localhost:5173,http://127.0.0.1:5173",
        ).split(",")
        if origin.strip()
    ]


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
