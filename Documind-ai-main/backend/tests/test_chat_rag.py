"""Tests for RAG chat, citations, follow-up questions, session isolation, ambiguous queries, and missing API key."""

from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.main import create_app
from app.database import get_db
from app.rag.vector_store import FAISSVectorStoreManager, get_vector_store
from app.routes.chat import get_chat_service
from app.routes.documents import get_document_service
from app.services.chat_service import ChatService
from app.services.document_service import DocumentService
from app.services.llm_service import LLMService
from tests.conftest import FakeLLMService, make_pdf_bytes


def test_chat_rag_citations_followup_and_session_isolation(
    api_client: TestClient,
    fake_llm: FakeLLMService,
) -> None:
    pdf = make_pdf_bytes(
        [
            "Project Apollo launches on October 15, 2026 with a budget of $2.4 million.",
            "The primary risk for Project Apollo is third-party cloud GPU availability.",
        ]
    )
    upload = api_client.post(
        "/api/documents/upload",
        files=[("files", ("apollo_plan.pdf", pdf, "application/pdf"))],
    ).json()
    doc_id = upload["documents"][0]["id"]

    # Turn 1 in Session A
    turn1 = api_client.post(
        "/api/chat",
        json={"message": "When does Project Apollo launch and what is its budget?", "top_k": 4},
    )
    assert turn1.status_code == 200
    data1 = turn1.json()
    session_a = data1["session_id"]
    assert len(data1["sources"]) >= 1
    assert data1["sources"][0]["document_name"] == "apollo_plan.pdf"
    assert data1["sources"][0]["page_number"] in (1, 2)

    # Turn 2: Follow-up question using pronoun "its" in Session A
    turn2 = api_client.post(
        "/api/chat",
        json={"session_id": session_a, "message": "What is its primary risk?"},
    )
    assert turn2.status_code == 200
    data2 = turn2.json()
    assert "Project Apollo" in (data2["standalone_query"] or "")
    assert len(fake_llm.contextualize_calls) >= 2
    assert len(fake_llm.contextualize_calls[-1]["history"]) == 2

    # Separate Session B should start clean with empty history
    turn_b = api_client.post(
        "/api/chat",
        json={
            "message": "What is the budget?",
            "document_ids": [doc_id],
        },
    )
    assert turn_b.status_code == 200
    session_b = turn_b.json()["session_id"]
    assert session_b != session_a

    hist_a = api_client.get(f"/api/chat/history/{session_a}").json()
    hist_b = api_client.get(f"/api/chat/history/{session_b}").json()
    assert len(hist_a["messages"]) == 4
    assert len(hist_b["messages"]) == 2

    # Clear Session A
    clear_resp = api_client.delete(f"/api/chat/history/{session_a}")
    assert clear_resp.status_code == 200
    assert clear_resp.json()["deleted_messages"] == 4
    assert api_client.get(f"/api/chat/history/{session_a}").json()["messages"] == []


def test_ambiguous_and_out_of_scope_questions(api_client: TestClient) -> None:
    pdf = make_pdf_bytes(["Acme Corp offers a 30-day money-back guarantee on annual plans."])
    api_client.post(
        "/api/documents/upload",
        files=[("files", ("acme_terms.pdf", pdf, "application/pdf"))],
    )

    out_of_scope = api_client.post(
        "/api/chat",
        json={"message": "What is the population of the Mars colony in 2099? (unrelated)"},
    )
    assert out_of_scope.status_code == 200
    assert "could not find enough information" in out_of_scope.json()["answer"].lower()

    ambiguous = api_client.post(
        "/api/chat",
        json={"message": "Explain it"},
    )
    assert ambiguous.status_code == 200
    assert "clarify" in ambiguous.json()["answer"].lower()


def test_missing_api_key_returns_clear_503_and_search_still_works(
    tmp_path,
    db_session: Session,
    vector_store: FAISSVectorStoreManager,
) -> None:
    no_key_settings = Settings(
        openai_api_key="your_openai_api_key_here",
        upload_dir=str(tmp_path / "uploads"),
        faiss_index_dir=str(tmp_path / "faiss"),
        database_url=f"sqlite:///{(tmp_path / 'nokey.db').as_posix()}",
    )
    app = create_app()
    real_llm = LLMService(no_key_settings)
    doc_service = DocumentService(
        settings=no_key_settings,
        vector_store=vector_store,
        llm_service=real_llm,
    )
    chat_service = ChatService(
        settings=no_key_settings,
        vector_store=vector_store,
        llm_service=real_llm,
    )

    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_settings] = lambda: no_key_settings
    app.dependency_overrides[get_document_service] = lambda: doc_service
    app.dependency_overrides[get_chat_service] = lambda: chat_service
    app.dependency_overrides[get_vector_store] = lambda: vector_store

    with TestClient(app) as client:
        health = client.get("/api/health").json()
        assert health["llm_configured"] is False

        # PDF upload and local FAISS semantic search work even without OpenAI API key
        pdf = make_pdf_bytes(["Local embeddings index documents without calling OpenAI."])
        up = client.post(
            "/api/documents/upload",
            files=[("files", ("offline.pdf", pdf, "application/pdf"))],
        )
        assert up.status_code == 201
        search = client.get("/api/documents/search", params={"q": "local embeddings"})
        assert search.status_code == 200
        assert len(search.json()["chunk_hits"]) >= 1

        # Chat clearly notifies missing API key with HTTP 503
        chat_resp = client.post("/api/chat", json={"message": "What does the doc say?"})
        assert chat_resp.status_code == 503
        assert chat_resp.json()["code"] == "MISSING_API_KEY"
