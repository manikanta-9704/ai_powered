"""Conversational RAG service managing sessions, history, follow-up rewriting, and citations."""

from __future__ import annotations

import json
import logging
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.models.chat import ChatMessage, ChatSession
from app.models.document import Document
from app.rag.retriever import format_context_for_prompt, hits_to_citations, retrieve_relevant_chunks
from app.rag.vector_store import FAISSVectorStoreManager, get_vector_store
from app.schemas.chat import (
    ChatHistoryResponse,
    ChatMessageResponse,
    ChatRequest,
    ChatResponse,
    ChatSessionResponse,
    ClearHistoryResponse,
)
from app.schemas.document import SourceCitation
from app.services.llm_service import LLMService
from app.utils.exceptions import NotFoundError, ValidationError

logger = logging.getLogger(__name__)


def _parse_int_list(raw_json: str | None) -> list[int]:
    if not raw_json:
        return []
    try:
        parsed = json.loads(raw_json)
        return [int(x) for x in parsed if isinstance(x, (int, str)) and str(x).isdigit()]
    except (json.JSONDecodeError, TypeError, ValueError):
        return []


def _parse_sources(raw_json: str | None) -> list[SourceCitation]:
    if not raw_json:
        return []
    try:
        items = json.loads(raw_json)
        return [SourceCitation(**item) for item in items]
    except Exception:
        return []


def _to_message_response(msg: ChatMessage) -> ChatMessageResponse:
    return ChatMessageResponse(
        id=msg.id,
        session_id=msg.session_id,
        role=msg.role,
        content=msg.content,
        standalone_query=msg.standalone_query,
        sources=_parse_sources(msg.sources_json),
        created_at=msg.created_at,
    )


class ChatService:
    """Orchestrates multi-turn conversational RAG over indexed PDF documents."""

    def __init__(
        self,
        *,
        settings: Settings | None = None,
        vector_store: FAISSVectorStoreManager | None = None,
        llm_service: LLMService | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.vector_store = vector_store or get_vector_store()
        self.llm_service = llm_service or LLMService(self.settings)

    def _validate_document_scope(self, db: Session, document_ids: list[int] | None) -> list[int] | None:
        if not document_ids:
            return None
        unique_ids = list(dict.fromkeys(document_ids))
        existing_docs = list(
            db.scalars(select(Document).where(Document.id.in_(unique_ids))).all()
        )
        found_ids = {d.id for d in existing_docs}
        missing = [doc_id for doc_id in unique_ids if doc_id not in found_ids]
        if missing:
            raise NotFoundError(
                f"Document ID(s) not found: {', '.join(map(str, missing))}.",
                code="DOCUMENT_NOT_FOUND",
            )
        return unique_ids

    @staticmethod
    def _derive_session_title(first_question: str) -> str:
        clean = " ".join(first_question.strip().split())
        if len(clean) <= 56:
            return clean or "New Conversation"
        return clean[:53].rstrip() + "..."

    def _get_or_create_session(
        self,
        db: Session,
        *,
        session_id: str | None,
        document_ids: list[int] | None,
        first_question: str,
    ) -> ChatSession:
        if session_id:
            existing = db.get(ChatSession, session_id)
            if existing is not None:
                if document_ids is not None:
                    existing.document_ids_json = json.dumps(document_ids)
                if existing.title == "New Conversation":
                    existing.title = self._derive_session_title(first_question)
                return existing

        resolved_id = (session_id or "").strip() or uuid4().hex
        session = ChatSession(
            id=resolved_id,
            title=self._derive_session_title(first_question),
            document_ids_json=json.dumps(document_ids or []),
        )
        db.add(session)
        db.flush()
        return session

    def ask(self, db: Session, request: ChatRequest) -> ChatResponse:
        """Process a user message through history contextualization, FAISS retrieval, and LLM generation."""
        question = request.message.strip()
        if not question:
            raise ValidationError("Question cannot be empty.", code="EMPTY_QUESTION")

        # Validate OpenAI configuration upfront so missing keys return a clear 503
        self.llm_service.ensure_configured()

        scoped_doc_ids = self._validate_document_scope(db, request.document_ids)
        session = self._get_or_create_session(
            db,
            session_id=request.session_id,
            document_ids=scoped_doc_ids,
            first_question=question,
        )

        # Load recent conversation history before saving current turn
        history_rows = list(
            db.scalars(
                select(ChatMessage)
                .where(ChatMessage.session_id == session.id)
                .order_by(ChatMessage.created_at.desc(), ChatMessage.id.desc())
                .limit(self.settings.max_history_messages)
            ).all()
        )
        history_rows.reverse()
        history_dicts = [{"role": row.role, "content": row.content} for row in history_rows]

        top_k = request.top_k or self.settings.default_top_k

        # Check whether any documents are currently indexed
        completed_doc_count = db.scalar(
            select(func.count(Document.id)).where(Document.status == "completed")
        ) or 0

        if completed_doc_count == 0 or self.vector_store.total_vectors == 0:
            standalone_query = question
            citations: list[SourceCitation] = []
            answer = (
                "No documents are currently indexed in DocuMind. "
                "Please upload one or more PDF files first so I can retrieve relevant sections and answer your question."
            )
        else:
            standalone_query = self.llm_service.contextualize_query(
                question=question,
                history=history_dicts,
            )
            hits = retrieve_relevant_chunks(
                vector_store=self.vector_store,
                query=standalone_query,
                top_k=top_k,
                document_ids=scoped_doc_ids,
                compare_mode=request.compare_mode,
            )
            context = format_context_for_prompt(hits)
            citations = hits_to_citations(hits)
            answer = self.llm_service.generate_rag_answer(
                question=question,
                context=context,
                history=history_dicts,
                compare_mode=request.compare_mode,
                temperature=request.temperature,
            )

        user_msg = ChatMessage(
            session_id=session.id,
            role="user",
            content=question,
            standalone_query=standalone_query if standalone_query != question else None,
            sources_json="[]",
        )
        assistant_msg = ChatMessage(
            session_id=session.id,
            role="assistant",
            content=answer,
            standalone_query=standalone_query,
            sources_json=json.dumps([c.model_dump() for c in citations]),
        )
        db.add(user_msg)
        db.add(assistant_msg)
        db.commit()
        db.refresh(session)
        db.refresh(assistant_msg)

        return ChatResponse(
            session_id=session.id,
            session_title=session.title,
            answer=answer,
            standalone_query=standalone_query,
            sources=citations,
            message=_to_message_response(assistant_msg),
            retrieval_config={
                "top_k": top_k,
                "document_ids": scoped_doc_ids or [],
                "compare_mode": request.compare_mode,
            },
        )

    def list_sessions(self, db: Session) -> list[ChatSessionResponse]:
        sessions = list(
            db.scalars(
                select(ChatSession).order_by(ChatSession.updated_at.desc(), ChatSession.created_at.desc())
            ).all()
        )
        results: list[ChatSessionResponse] = []
        for session in sessions:
            msg_count = len(session.messages)
            last_preview = None
            if session.messages:
                text = session.messages[-1].content.strip()
                last_preview = text[:90] + ("..." if len(text) > 90 else "")
            results.append(
                ChatSessionResponse(
                    id=session.id,
                    title=session.title,
                    document_ids=_parse_int_list(session.document_ids_json),
                    message_count=msg_count,
                    last_message_preview=last_preview,
                    created_at=session.created_at,
                    updated_at=session.updated_at,
                )
            )
        return results

    def get_history(self, db: Session, session_id: str) -> ChatHistoryResponse:
        session = db.get(ChatSession, session_id)
        if session is None:
            return ChatHistoryResponse(
                session_id=session_id,
                title="New Conversation",
                document_ids=[],
                messages=[],
            )
        return ChatHistoryResponse(
            session_id=session.id,
            title=session.title,
            document_ids=_parse_int_list(session.document_ids_json),
            messages=[_to_message_response(m) for m in session.messages],
        )

    def clear_history(self, db: Session, session_id: str) -> ClearHistoryResponse:
        session = db.get(ChatSession, session_id)
        if session is None:
            return ClearHistoryResponse(
                session_id=session_id,
                cleared=True,
                deleted_messages=0,
                message="Session had no saved messages.",
            )
        deleted_count = len(session.messages)
        db.delete(session)
        db.commit()
        return ClearHistoryResponse(
            session_id=session_id,
            cleared=True,
            deleted_messages=deleted_count,
            message=f"Cleared conversation session '{session_id}' ({deleted_count} messages).",
        )
