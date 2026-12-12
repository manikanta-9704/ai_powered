"""Tests for embedding generation, FAISS indexing, persistence, filtering, and deletion."""

from __future__ import annotations

from pathlib import Path

from langchain_core.documents import Document as LangChainDocument

from app.rag.embeddings import DocuMindEmbeddings
from app.rag.vector_store import FAISSVectorStoreManager
from tests.conftest import DeterministicTestEmbeddings


def test_faiss_indexing_persistence_filtering_and_deletion(tmp_path: Path) -> None:
    index_dir = tmp_path / "faiss"
    embedder = DeterministicTestEmbeddings()
    store = FAISSVectorStoreManager(index_dir=index_dir, embeddings=embedder)

    chunks = [
        LangChainDocument(
            page_content="Employees receive 20 days of annual paid vacation leave.",
            metadata={"vector_id": "doc_1_chunk_0", "document_id": 1, "filename": "hr.pdf", "page_number": 1, "chunk_index": 0},
        ),
        LangChainDocument(
            page_content="Expense reimbursements require manager approval within 14 days.",
            metadata={"vector_id": "doc_1_chunk_1", "document_id": 1, "filename": "hr.pdf", "page_number": 2, "chunk_index": 1},
        ),
        LangChainDocument(
            page_content="Kubernetes clusters use autoscaling node groups in production.",
            metadata={"vector_id": "doc_2_chunk_0", "document_id": 2, "filename": "infra.pdf", "page_number": 1, "chunk_index": 0},
        ),
    ]
    ids = store.add_chunks(chunks)
    assert len(ids) == 3
    assert store.total_vectors == 3

    # Verify persistence by creating a fresh manager pointing to the same folder
    reloaded = FAISSVectorStoreManager(index_dir=index_dir, embeddings=embedder)
    assert reloaded.total_vectors == 3

    hits = reloaded.similarity_search("paid vacation leave days", k=2)
    assert len(hits) == 2
    assert hits[0][0].metadata["filename"] == "hr.pdf"
    assert hits[0][0].metadata["page_number"] == 1

    # Document-specific filter must return only doc 2 chunks
    filtered = reloaded.similarity_search("vacation", k=4, document_ids=[2])
    assert len(filtered) == 1
    assert filtered[0][0].metadata["document_id"] == 2

    # Balanced multi-document search ensures both documents are represented
    balanced = reloaded.balanced_multi_doc_search("policy and infrastructure", document_ids=[1, 2], k_per_doc=1)
    assert {doc.metadata["document_id"] for doc, _ in balanced} == {1, 2}

    # Delete doc 1 vectors cleanly
    removed_1 = reloaded.delete_document_vectors(1)
    assert removed_1 == 2
    assert reloaded.total_vectors == 1

    # Delete remaining doc 2 vectors cleanly without empty-index errors
    removed_2 = reloaded.delete_document_vectors(2)
    assert removed_2 == 1
    assert reloaded.total_vectors == 0
    assert not reloaded.index_file.exists()


def test_sentence_transformer_embedding_generation() -> None:
    """Verify real HuggingFace SentenceTransformer produces normalized semantic vectors."""
    embedder = DocuMindEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
    doc_vecs = embedder.embed_documents(
        [
            "Quarterly financial revenue grew by 24 percent.",
            "Sourdough bread baking requires natural fermentation.",
        ]
    )
    query_vec = embedder.embed_query("How much did revenue grow this quarter?")

    assert len(doc_vecs) == 2
    assert len(doc_vecs[0]) == len(query_vec) == 384

    # Dot product of normalized vectors equals cosine similarity
    sim_finance = sum(a * b for a, b in zip(doc_vecs[0], query_vec, strict=True))
    sim_bread = sum(a * b for a, b in zip(doc_vecs[1], query_vec, strict=True))
    assert sim_finance > sim_bread
