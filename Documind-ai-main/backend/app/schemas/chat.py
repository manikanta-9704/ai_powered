"""Schemas for conversational Q&A, sessions, and persistent chat history."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.document import SourceCitation


class ChatRequest(BaseModel):
    session_id: str | None = Field(default=None, max_length=64)
    message: str = Field(..., min_length=1, max_length=4000)
    document_ids: list[int] | None = None
    top_k: int | None = Field(default=None, ge=1, le=20)
    temperature: float | None = Field(default=None, ge=0.0, le=2.0)
    compare_mode: bool = False


class ChatMessageResponse(BaseModel):
    id: int
    session_id: str
    role: str
    content: str
    standalone_query: str | None = None
    sources: list[SourceCitation] = Field(default_factory=list)
    created_at: datetime


class ChatResponse(BaseModel):
    session_id: str
    session_title: str
    answer: str
    standalone_query: str | None = None
    sources: list[SourceCitation] = Field(default_factory=list)
    message: ChatMessageResponse
    retrieval_config: dict[str, object] = Field(default_factory=dict)


class ChatSessionResponse(BaseModel):
    id: str
    title: str
    document_ids: list[int] = Field(default_factory=list)
    message_count: int
    last_message_preview: str | None = None
    created_at: datetime
    updated_at: datetime


class ChatHistoryResponse(BaseModel):
    session_id: str
    title: str
    document_ids: list[int] = Field(default_factory=list)
    messages: list[ChatMessageResponse] = Field(default_factory=list)


class ClearHistoryResponse(BaseModel):
    session_id: str
    cleared: bool
    deleted_messages: int
    message: str
