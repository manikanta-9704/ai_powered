"""Application configuration management via environment variables."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_DIR.parent
ENV_FILE_PATH = BACKEND_DIR / ".env"

_PLACEHOLDER_KEYS = {
    "",
    "your_openai_api_key_here",
    "sk-your-key-here",
    "changeme",
}


class Settings(BaseSettings):
    """Strongly typed runtime configuration for DocuMind."""

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE_PATH),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "DocuMind"
    app_env: str = "development"
    debug: bool = True
    log_level: str = "INFO"

    # LLM / OpenAI configuration
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_temperature: float = Field(default=0.2, ge=0.0, le=2.0)
    openai_base_url: str | None = None

    # Embeddings & Vector Store
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    faiss_index_dir: str = "data/faiss_index"

    # Storage & Document Ingestion
    upload_dir: str = "data/uploads"
    database_url: str = "sqlite:///data/documind.db"
    max_file_size_mb: int = Field(default=25, ge=1, le=200)
    default_chunk_size: int = Field(default=800, ge=100, le=4000)
    default_chunk_overlap: int = Field(default=150, ge=0, le=1000)
    default_extraction_engine: Literal["auto", "pymupdf", "pdfplumber"] = "auto"

    # Retrieval & Memory
    default_top_k: int = Field(default=4, ge=1, le=20)
    max_history_messages: int = Field(default=8, ge=0, le=40)

    # CORS
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    def resolve_path(self, raw_path: str | Path) -> Path:
        """Resolve relative paths against the project root for working-dir independence."""
        path = Path(raw_path)
        if path.is_absolute():
            return path
        return (PROJECT_ROOT / path).resolve()

    @property
    def upload_path(self) -> Path:
        return self.resolve_path(self.upload_dir)

    @property
    def faiss_index_path(self) -> Path:
        return self.resolve_path(self.faiss_index_dir)

    @property
    def resolved_database_url(self) -> str:
        """Resolve relative SQLite URLs relative to PROJECT_ROOT."""
        prefix = "sqlite:///"
        if not self.database_url.startswith(prefix):
            return self.database_url
        db_location = self.database_url[len(prefix) :]
        if db_location == ":memory:" or db_location.startswith("file:"):
            return self.database_url
        # Detect already-absolute Windows (C:/...) or POSIX (/...) paths
        if db_location.startswith("/") or (len(db_location) >= 2 and db_location[1] == ":"):
            return self.database_url
        abs_path = self.resolve_path(db_location)
        return f"sqlite:///{abs_path.as_posix()}"

    @property
    def max_file_size_bytes(self) -> int:
        return self.max_file_size_mb * 1024 * 1024

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    def is_openai_configured(self) -> bool:
        key = (self.openai_api_key or "").strip()
        return key not in _PLACEHOLDER_KEYS and len(key) >= 10


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
