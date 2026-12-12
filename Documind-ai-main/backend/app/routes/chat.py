"""Conversational Q&A and session history management routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.chat import (
    ChatHistoryResponse,
    ChatRequest,
    ChatResponse,
    ChatSessionResponse,
    ClearHistoryResponse,
)
from app.services.chat_service import ChatService

router = APIRouter(prefix="/chat", tags=["Chat"])


def get_chat_service() -> ChatService:
    return ChatService()


@router.post("", response_model=ChatResponse)
def chat_with_documents(
    payload: ChatRequest,
    db: Session = Depends(get_db),
    service: ChatService = Depends(get_chat_service),
) -> ChatResponse:
    """Ask a natural-language question with conversational memory and RAG citations."""
    return service.ask(db, payload)


@router.get("/sessions", response_model=list[ChatSessionResponse])
def list_chat_sessions(
    db: Session = Depends(get_db),
    service: ChatService = Depends(get_chat_service),
) -> list[ChatSessionResponse]:
    """List saved conversation sessions ordered by most recently updated."""
    return service.list_sessions(db)


@router.get("/history/{session_id}", response_model=ChatHistoryResponse)
def get_chat_history(
    session_id: str,
    db: Session = Depends(get_db),
    service: ChatService = Depends(get_chat_service),
) -> ChatHistoryResponse:
    """Fetch full message history and citations for a conversation session."""
    return service.get_history(db, session_id)


@router.delete("/history/{session_id}", response_model=ClearHistoryResponse)
def delete_chat_history(
    session_id: str,
    db: Session = Depends(get_db),
    service: ChatService = Depends(get_chat_service),
) -> ClearHistoryResponse:
    """Delete/clear all messages belonging to a conversation session."""
    return service.clear_history(db, session_id)
