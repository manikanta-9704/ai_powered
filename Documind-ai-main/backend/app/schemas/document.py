"""Schemas for document upload, listing, search, summarization, and comparison."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class SourceCitation(BaseModel):
    document_id: int
    document_name: str
    page_number: int
    chunk_index: int
    score: float
    snippet: str
    vector_id: str | None = None


class DocumentChunkPreview(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    chunk_index: int
    page_number: int
    char_count: int
    content: str


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    original_filename: str
    file_size_bytes: int
    title: str | None = None
    author: str | None = None
    page_count: int
    chunk_count: int
    char_count: int
    chunk_size: int
    chunk_overlap: int
    extraction_engine: str
    status: str
    error_message: str | None = None
    has_summary: bool = False
    created_at: datetime
    updated_at: datetime


class DocumentDetailResponse(DocumentResponse):
    sample_chunks: list[DocumentChunkPreview] = Field(default_factory=list)


class DocumentUploadResponse(BaseModel):
    documents: list[DocumentResponse]
    total_uploaded: int
    indexed_count: int
    failed_count: int


class DocumentDeleteResponse(BaseModel):
    id: int
    deleted: bool
    removed_vectors: int
    message: str


class DocumentReindexRequest(BaseModel):
    chunk_size: int = Field(default=800, ge=100, le=4000)
    chunk_overlap: int = Field(default=150, ge=0, le=1000)
    extraction_engine: Literal["auto", "pymupdf", "pdfplumber"] = "auto"

    @model_validator(mode="after")
    def validate_overlap(self) -> DocumentReindexRequest:
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("chunk_overlap must be strictly less than chunk_size.")
        return self


class DocumentSummarizeRequest(BaseModel):
    style: Literal["executive", "bullet_points", "detailed"] = "executive"
    force_refresh: bool = False


class DocumentSummaryResponse(BaseModel):
    document_id: int
    document_name: str
    style: str
    summary: str
    cached: bool
    page_count: int


class DocumentCompareRequest(BaseModel):
    document_ids: list[int] = Field(..., min_length=2)
    question: str | None = Field(default=None, max_length=2000)
    top_k_per_doc: int = Field(default=3, ge=1, le=8)

    @model_validator(mode="after")
    def validate_unique_documents(self) -> DocumentCompareRequest:
        unique_ids = list(dict.fromkeys(self.document_ids))
        if len(unique_ids) < 2:
            raise ValueError("Please select at least 2 distinct documents to compare.")
        self.document_ids = unique_ids
        return self


class DocumentCompareResponse(BaseModel):
    document_ids: list[int]
    document_names: list[str]
    question: str
    comparison: str
    sources: list[SourceCitation]


class DocumentSearchHit(BaseModel):
    document_id: int
    document_name: str
    page_number: int
    chunk_index: int
    score: float
    snippet: str
    match_type: Literal["semantic", "keyword"]


class DocumentSearchResponse(BaseModel):
    query: str
    matching_documents: list[DocumentResponse]
    chunk_hits: list[DocumentSearchHit]
