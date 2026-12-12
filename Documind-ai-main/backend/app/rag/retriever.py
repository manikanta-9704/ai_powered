"""Semantic retrieval and context formatting utilities."""

from __future__ import annotations

from langchain_core.documents import Document as LangChainDocument

from app.rag.vector_store import FAISSVectorStoreManager
from app.schemas.document import SourceCitation


def retrieve_relevant_chunks(
    *,
    vector_store: FAISSVectorStoreManager,
    query: str,
    top_k: int = 4,
    document_ids: list[int] | None = None,
    compare_mode: bool = False,
) -> list[tuple[LangChainDocument, float]]:
    """Retrieve top-K chunks globally, filtered by document_ids, or balanced across compared docs."""
    if compare_mode and document_ids and len(document_ids) >= 2:
        k_per_doc = max(2, min(4, max(top_k // len(document_ids), 2)))
        return vector_store.balanced_multi_doc_search(
            query,
            document_ids=document_ids,
            k_per_doc=k_per_doc,
        )
    return vector_store.similarity_search(
        query,
        k=top_k,
        document_ids=document_ids,
    )


def hits_to_citations(
    hits: list[tuple[LangChainDocument, float]],
    *,
    snippet_limit: int = 260,
) -> list[SourceCitation]:
    """Convert raw FAISS hits into API-ready SourceCitation schemas."""
    citations: list[SourceCitation] = []
    for doc, score in hits:
        meta = doc.metadata or {}
        text = doc.page_content.strip()
        snippet = text[:snippet_limit] + ("..." if len(text) > snippet_limit else "")
        citations.append(
            SourceCitation(
                document_id=int(meta.get("document_id", 0)),
                document_name=str(meta.get("filename", "Unknown Document")),
                page_number=int(meta.get("page_number", 1)),
                chunk_index=int(meta.get("chunk_index", 0)),
                score=round(float(score), 4),
                snippet=snippet,
                vector_id=meta.get("vector_id"),
            )
        )
    return citations


def format_context_for_prompt(hits: list[tuple[LangChainDocument, float]]) -> str:
    """Format retrieved chunks with explicit source headers for grounded LLM citations."""
    if not hits:
        return "No relevant document excerpts were retrieved."

    blocks: list[str] = []
    for idx, (doc, score) in enumerate(hits, start=1):
        meta = doc.metadata or {}
        filename = meta.get("filename", "Unknown Document")
        page = meta.get("page_number", 1)
        blocks.append(
            f"[Excerpt {idx} | Document: {filename} | Page: {page} | Relevance: {score:.2f}]\n"
            f"{doc.page_content.strip()}"
        )
    return "\n\n---\n\n".join(blocks)
