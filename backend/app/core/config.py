from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR.parent / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    google_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"
    gemini_pro_model: str = "gemini-2.0-flash"
    gemini_embedding_model: str = "models/text-embedding-004"

    jwt_secret: str = "change-me-to-a-long-random-secret"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440
    demo_admin_email: str = "admin@supportpilot.ai"
    demo_admin_password: str = "SupportPilot2026!"

    database_url: str = f"sqlite:///{BASE_DIR / 'storage' / 'supportpilot.db'}"
    chroma_path: str = str(BASE_DIR / "storage" / "chroma")
    upload_dir: str = str(BASE_DIR / "storage" / "uploads")
    max_upload_mb: int = 10

    frontend_url: str = "http://localhost:3000"
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000

    github_token: str = ""
    github_repo: str = ""

    environment: str = "development"
    rate_limit: str = "60/minute"

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()
