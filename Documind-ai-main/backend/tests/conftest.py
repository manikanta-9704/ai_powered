"""Pytest fixtures for isolated database, storage, FAISS index, PDF generation, and API client."""

from __future__ import annotations

import hashlib
import math
import re
from collections.abc import Generator
from pathlib import Path

import pymupdf
import pytest
from fastapi.testclient import TestClient
from langchain_core.embeddings import Embeddings
from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings, get_settings
from app.database import Base, create_db_engine, get_db
from app.main import create_app
from app.rag.vector_store import FAISSVectorStoreManager
from app.routes.chat import get_chat_service
from app.routes.documents import get_document_service
from app.services.chat_service import ChatService
from app.services.document_service import DocumentService
from app.services.llm_service import LLMService


class DeterministicTestEmbeddings(Embeddings):
    """Fast deterministic normalized bag-of-tokens embedding for unit/API tests."""

    def __init__(self, dim: int = 128) -> None:
        self.dim = dim

    def _embed(self, text: str) -> list[float]:
        vec = [0.0] * self.dim
        tokens = re.findall(r"[a-z0-9]+", text.lower())
        if not tokens:
            vec[0] = 1.0
            return vec
        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            idx = int.from_bytes(digest[:4], "little") % self.dim
            sign = 1.0 if (digest[4] % 2 == 0) else -1.0
            vec[idx] += sign
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed(text)


def make_pdf_bytes(
    pages: list[str],
    *,
    title: str | None = None,
    author: str | None = None,
) -> bytes:
    """Create a real multi-page PDF in memory using PyMuPDF."""
    doc = pymupdf.open()
    for page_text in pages:
        page = doc.new_page()
        if page_text:
            rect = pymupdf.Rect(50, 50, 545, 790)
            page.insert_textbox(rect, page_text, fontsize=11)
    if title or author:
        doc.set_metadata(
            {
                "title": title or "",
                "author": author or "",
            }
        )
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


@pytest.fixture()
def test_settings(tmp_path: Path) -> Settings:
    upload_dir = tmp_path / "uploads"
    faiss_dir = tmp_path / "faiss_index"
    db_path = tmp_path / "test_documind.db"
    upload_dir.mkdir(parents=True, exist_ok=True)
    faiss_dir.mkdir(parents=True, exist_ok=True)
    return Settings(
        openai_api_key="sk-test-1234567890abcdef",
        openai_model="gpt-4o-mini",
        upload_dir=str(upload_dir),
        faiss_index_dir=str(faiss_dir),
        database_url=f"sqlite:///{db_path.as_posix()}",
        max_file_size_mb=2,
        default_chunk_size=500,
        default_chunk_overlap=100,
        default_top_k=4,
    )


@pytest.fixture()
def db_session(test_settings: Settings) -> Generator[Session, None, None]:
    engine = create_db_engine(test_settings.resolved_database_url)
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture()
def vector_store(test_settings: Settings) -> FAISSVectorStoreManager:
    return FAISSVectorStoreManager(
        index_dir=test_settings.faiss_index_path,
        embeddings=DeterministicTestEmbeddings(),
    )


class FakeLLMService(LLMService):
    """Configurable mock LLMService avoiding external network calls in API tests."""

    def __init__(self, settings: Settings) -> None:
        super().__init__(settings)
        self.contextualize_calls: list[dict] = []
        self.qa_calls: list[dict] = []
        self.summarize_calls: list[dict] = []

    def contextualize_query(self, *, question: str, history) -> str:
        self.ensure_configured()
        self.contextualize_calls.append({"question": question, "history": list(history)})
        if history and any(p in question.lower() for p in ("it", "its", "they", "that", "more")):
            last_user = next(
                (m["content"] for m in reversed(history) if m["role"] == "user"),
                "",
            )
            return f"{last_user} {question}".strip()
        return question.strip()

    def generate_rag_answer(
        self,
        *,
        question: str,
        context: str,
        history=(),
        compare_mode: bool = False,
        temperature: float | None = None,
    ) -> str:
        self.ensure_configured()
        self.qa_calls.append(
            {
                "question": question,
                "context": context,
                "history": list(history),
                "compare_mode": compare_mode,
            }
        )
        if "unrelated" in question.lower() or "mars colony" in question.lower():
            return "I could not find enough information in the uploaded documents to answer this question."
        if "ambiguous" in question.lower() or question.strip().lower() in {"explain it", "details?"}:
            return (
                "Could you clarify which specific topic or document section you mean? "
                "Here is what the retrieved context mentions: " + context[:180]
            )
        if compare_mode:
            return f"Comparison summary based on retrieved passages:\n\n{context[:260]}"
        return f"Grounded answer for '{question}' based on context: {context[:220]}"

    def summarize_document(self, *, document_name: str, excerpts: str, style: str = "executive") -> str:
        self.ensure_configured()
        self.summarize_calls.append({"document_name": document_name, "style": style})
        return f"[{style.upper()}] Summary of {document_name}: {excerpts[:180]}"


@pytest.fixture()
def fake_llm(test_settings: Settings) -> FakeLLMService:
    return FakeLLMService(test_settings)


@pytest.fixture()
def api_client(
    test_settings: Settings,
    db_session: Session,
    vector_store: FAISSVectorStoreManager,
    fake_llm: FakeLLMService,
) -> Generator[TestClient, None, None]:
    app = create_app()

    def _override_db():
        try:
            yield db_session
        finally:
            pass

    doc_service = DocumentService(
        settings=test_settings,
        vector_store=vector_store,
        llm_service=fake_llm,
    )
    chat_service = ChatService(
        settings=test_settings,
        vector_store=vector_store,
        llm_service=fake_llm,
    )

    app.dependency_overrides[get_db] = _override_db
    app.dependency_overrides[get_settings] = lambda: test_settings
    app.dependency_overrides[get_document_service] = lambda: doc_service
    app.dependency_overrides[get_chat_service] = lambda: chat_service

    # Also override route dependency for get_vector_store in health route
    from app.rag.vector_store import get_vector_store

    app.dependency_overrides[get_vector_store] = lambda: vector_store

    with TestClient(app) as client:
        yield client
