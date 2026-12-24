"""Application configuration loaded from environment variables."""
from __future__ import annotations

import os
from pathlib import Path
from typing import List

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
FRONTEND_DIR = PROJECT_ROOT / "frontend"
UPLOADS_DIR = BASE_DIR / "uploads"
DATABASE_DIR = PROJECT_ROOT / "database"

# Ensure required runtime directories exist
DATABASE_DIR.mkdir(parents=True, exist_ok=True)
for _sub in ("notices", "events", "documents", "complaints"):
    (UPLOADS_DIR / _sub).mkdir(parents=True, exist_ok=True)


def _load_env_file() -> None:
    """Load key=value pairs from backend/.env if python-dotenv is installed or manually."""
    env_path = BASE_DIR / ".env"
    if not env_path.exists():
        return
    try:
        from dotenv import load_dotenv  # type: ignore

        load_dotenv(env_path)
    except ImportError:
        for line in env_path.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or "=" not in stripped:
                continue
            key, val = stripped.split("=", 1)
            os.environ.setdefault(key.strip(), val.strip().strip('"').strip("'"))


_load_env_file()


class Settings:
    """Runtime settings for SmartCampus backend."""

    APP_NAME: str = os.getenv("APP_NAME", "SmartCampus")
    APP_ENV: str = os.getenv("APP_ENV", "development")
    DEBUG: bool = os.getenv("DEBUG", "true").lower() in ("1", "true", "yes")

    def __init__(self) -> None:
        raw_db_url = os.getenv("DATABASE_URL", "")
        if not raw_db_url:
            db_file = (DATABASE_DIR / "smartcampus.db").resolve()
            raw_db_url = f"sqlite:///{db_file.as_posix()}"
        elif raw_db_url.startswith("sqlite:///../"):
            rel = raw_db_url.replace("sqlite:///../", "", 1)
            raw_db_url = f"sqlite:///{(PROJECT_ROOT / rel).resolve().as_posix()}"
        self.DATABASE_URL: str = raw_db_url

        self.SECRET_KEY: str = os.getenv(
            "SECRET_KEY", "smartcampus-dev-only-secret-change-in-production-2026"
        )
        self.JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
        self.ACCESS_TOKEN_EXPIRE_MINUTES: int = int(
            os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "720")
        )

        origins = os.getenv(
            "CORS_ORIGINS",
            "http://127.0.0.1:8001,http://localhost:8001,http://127.0.0.1:8000,http://localhost:8000,http://127.0.0.1:5500,http://localhost:5500",
        )
        self.CORS_ORIGINS: List[str] = [o.strip() for o in origins.split(",") if o.strip()]

        # Groq API settings (stored strictly on the server via backend/.env).
        self.GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "").strip()
        self.GROQ_MODEL: str = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b").strip()

        # Optional server-side invite code enabling controlled faculty self-registration.
        # Leave empty to keep faculty creation strictly Admin-only via /api/users.
        self.FACULTY_INVITE_CODE: str = os.getenv("FACULTY_INVITE_CODE", "").strip()

        self.MAX_UPLOAD_SIZE_MB: int = int(os.getenv("MAX_UPLOAD_SIZE_MB", "10"))
        self.MAX_UPLOAD_SIZE_BYTES: int = self.MAX_UPLOAD_SIZE_MB * 1024 * 1024

        self.LOGIN_RATE_LIMIT_MAX_ATTEMPTS: int = int(
            os.getenv("LOGIN_RATE_LIMIT_MAX_ATTEMPTS", "10")
        )
        self.LOGIN_RATE_LIMIT_WINDOW_SECONDS: int = int(
            os.getenv("LOGIN_RATE_LIMIT_WINDOW_SECONDS", "300")
        )
        # Per-user rate limit for the AI assistant to prevent Groq credit/quota abuse.
        self.ASSISTANT_RATE_LIMIT_MAX_REQUESTS: int = int(
            os.getenv("ASSISTANT_RATE_LIMIT_MAX_REQUESTS", "20")
        )
        self.ASSISTANT_RATE_LIMIT_WINDOW_SECONDS: int = int(
            os.getenv("ASSISTANT_RATE_LIMIT_WINDOW_SECONDS", "60")
        )

        self.ALLOWED_DOCUMENT_EXTENSIONS = {".pdf", ".docx", ".xlsx"}
        self.ALLOWED_ATTACHMENT_EXTENSIONS = {".pdf", ".docx", ".xlsx", ".png", ".jpg", ".jpeg", ".webp"}


settings = Settings()
