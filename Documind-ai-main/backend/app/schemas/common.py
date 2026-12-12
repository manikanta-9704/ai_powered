"""Shared system, health, settings, and error schemas."""

from __future__ import annotations

from pydantic import BaseModel


class ErrorResponse(BaseModel):
    detail: str
    code: str


class HealthResponse(BaseModel):
    status: str
    app_name: str
    version: str
    database: str
    vector_store_ready: bool
    indexed_documents: int
    total_vectors: int
    llm_configured: bool
    embedding_model: str


class SettingsResponse(BaseModel):
    app_name: str
    openai_model: str
    openai_temperature: float
    llm_configured: bool
    embedding_model: str
    default_chunk_size: int
    default_chunk_overlap: int
    default_top_k: int
    default_extraction_engine: str
    max_file_size_mb: int
    chunk_size_presets: list[int]
    chunk_overlap_presets: list[int]
