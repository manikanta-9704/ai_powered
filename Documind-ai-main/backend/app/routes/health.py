"""Health check and non-sensitive runtime settings endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.database import get_db
from app.models.document import Document
from app.rag.chunker import CHUNK_OVERLAP_PRESETS, CHUNK_SIZE_PRESETS
from app.rag.vector_store import FAISSVectorStoreManager, get_vector_store
from app.schemas.common import HealthResponse, SettingsResponse

router = APIRouter(tags=["System"])


@router.get("/health", response_model=HealthResponse)
def health_check(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    vector_store: FAISSVectorStoreManager = Depends(get_vector_store),
) -> HealthResponse:
    """Verify API, SQLite database, FAISS vector store, and LLM configuration status."""
    db_status = "ok"
    indexed_documents = 0
    try:
        db.execute(text("SELECT 1"))
        indexed_documents = (
            db.scalar(select(func.count(Document.id)).where(Document.status == "completed"))
            or 0
        )
    except Exception:
        db_status = "error"

    return HealthResponse(
        status="healthy" if db_status == "ok" else "degraded",
        app_name=settings.app_name,
        version="1.0.0",
        database=db_status,
        vector_store_ready=vector_store.is_ready(),
        indexed_documents=indexed_documents,
        total_vectors=vector_store.total_vectors,
        llm_configured=settings.is_openai_configured(),
        embedding_model=settings.embedding_model,
    )


@router.get("/settings", response_model=SettingsResponse)
def get_public_settings(settings: Settings = Depends(get_settings)) -> SettingsResponse:
    """Return safe, non-sensitive configuration defaults for the dashboard UI."""
    return SettingsResponse(
        app_name=settings.app_name,
        openai_model=settings.openai_model,
        openai_temperature=settings.openai_temperature,
        llm_configured=settings.is_openai_configured(),
        embedding_model=settings.embedding_model,
        default_chunk_size=settings.default_chunk_size,
        default_chunk_overlap=settings.default_chunk_overlap,
        default_top_k=settings.default_top_k,
        default_extraction_engine=settings.default_extraction_engine,
        max_file_size_mb=settings.max_file_size_mb,
        chunk_size_presets=list(CHUNK_SIZE_PRESETS),
        chunk_overlap_presets=list(CHUNK_OVERLAP_PRESETS),
    )
