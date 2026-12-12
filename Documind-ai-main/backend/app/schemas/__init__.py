"""Pydantic request and response schemas for the DocuMind API."""

from app.schemas.chat import (
    ChatHistoryResponse,
    ChatMessageResponse,
    ChatRequest,
    ChatResponse,
    ChatSessionResponse,
    ClearHistoryResponse,
)
from app.schemas.common import ErrorResponse, HealthResponse, SettingsResponse
from app.schemas.document import (
    DocumentChunkPreview,
    DocumentCompareRequest,
    DocumentCompareResponse,
    DocumentDeleteResponse,
    DocumentDetailResponse,
    DocumentReindexRequest,
    DocumentResponse,
    DocumentSearchHit,
    DocumentSearchResponse,
    DocumentSummarizeRequest,
    DocumentSummaryResponse,
    DocumentUploadResponse,
    SourceCitation,
)

__all__ = [
    "ErrorResponse",
    "HealthResponse",
    "SettingsResponse",
    "SourceCitation",
    "DocumentChunkPreview",
    "DocumentResponse",
    "DocumentDetailResponse",
    "DocumentUploadResponse",
    "DocumentDeleteResponse",
    "DocumentReindexRequest",
    "DocumentSummarizeRequest",
    "DocumentSummaryResponse",
    "DocumentCompareRequest",
    "DocumentCompareResponse",
    "DocumentSearchHit",
    "DocumentSearchResponse",
    "ChatRequest",
    "ChatMessageResponse",
    "ChatResponse",
    "ChatSessionResponse",
    "ChatHistoryResponse",
    "ClearHistoryResponse",
]
