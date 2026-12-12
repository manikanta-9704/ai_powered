"""Persistent FAISS vector store manager with filtered and balanced retrieval."""

from __future__ import annotations

import logging
import threading
from pathlib import Path

from langchain_community.vectorstores import FAISS
from langchain_community.vectorstores.utils import DistanceStrategy
from langchain_core.documents import Document as LangChainDocument
from langchain_core.embeddings import Embeddings

from app.config import get_settings
from app.rag.embeddings import get_embedding_model
from app.utils.exceptions import VectorStoreError

logger = logging.getLogger(__name__)


class FAISSVectorStoreManager:
    """Thread-safe persistent wrapper around LangChain's FAISS vector store."""

    def __init__(
        self,
        index_dir: str | Path | None = None,
        embeddings: Embeddings | None = None,
    ) -> None:
        settings = get_settings()
        self.index_dir = Path(index_dir) if index_dir else settings.faiss_index_path
        self.index_dir.mkdir(parents=True, exist_ok=True)
        self._embeddings = embeddings
        self._lock = threading.RLock()
        self._store: FAISS | None = None
        self._load_attempted = False

    @property
    def embeddings(self) -> Embeddings:
        if self._embeddings is None:
            self._embeddings = get_embedding_model()
        return self._embeddings

    @property
    def index_file(self) -> Path:
        return self.index_dir / "index.faiss"

    @property
    def docstore_file(self) -> Path:
        return self.index_dir / "index.pkl"

    def _index_exists_on_disk(self) -> bool:
        return self.index_file.exists() and self.docstore_file.exists()

    def _ensure_loaded(self) -> FAISS | None:
        with self._lock:
            if self._store is not None:
                return self._store
            if self._load_attempted and not self._index_exists_on_disk():
                return None
            self._load_attempted = True
            if self._index_exists_on_disk():
                try:
                    self._store = FAISS.load_local(
                        folder_path=str(self.index_dir),
                        embeddings=self.embeddings,
                        allow_dangerous_deserialization=True,
                        distance_strategy=DistanceStrategy.MAX_INNER_PRODUCT,
                    )
                    logger.info(
                        "Loaded FAISS index from %s (%d vectors)",
                        self.index_dir,
                        self.total_vectors,
                    )
                except Exception as exc:
                    logger.error("Failed to load FAISS index from %s: %s", self.index_dir, exc)
                    raise VectorStoreError("Failed to load local FAISS vector index.") from exc
            return self._store

    @property
    def total_vectors(self) -> int:
        with self._lock:
            store = self._ensure_loaded()
            if store is None or store.index is None:
                return 0
            return int(store.index.ntotal)

    def is_ready(self) -> bool:
        return self.index_dir.exists()

    def add_chunks(self, chunks: list[LangChainDocument]) -> list[str]:
        """Embed and persist document chunks in FAISS, returning assigned vector IDs."""
        if not chunks:
            return []

        ids = [
            str(chunk.metadata.get("vector_id") or f"doc_{chunk.metadata['document_id']}_chunk_{i}")
            for i, chunk in enumerate(chunks)
        ]

        with self._lock:
            try:
                store = self._ensure_loaded()
                if store is None:
                    self._store = FAISS.from_documents(
                        documents=chunks,
                        embedding=self.embeddings,
                        ids=ids,
                        distance_strategy=DistanceStrategy.MAX_INNER_PRODUCT,
                    )
                else:
                    store.add_documents(documents=chunks, ids=ids)
                self._persist_locked()
                logger.info("Indexed %d chunks into FAISS (total=%d)", len(chunks), self.total_vectors)
                return ids
            except Exception as exc:
                logger.exception("Error indexing chunks into FAISS")
                raise VectorStoreError(f"Failed to index chunks in FAISS: {exc}") from exc

    def delete_document_vectors(
        self,
        document_id: int,
        vector_ids: list[str] | None = None,
    ) -> int:
        """Delete all vectors belonging to a document and persist the updated index."""
        with self._lock:
            store = self._ensure_loaded()
            if store is None or store.index.ntotal == 0:
                return 0

            existing_ids = list(store.index_to_docstore_id.values())
            if vector_ids is not None:
                ids_to_delete = [vid for vid in vector_ids if vid in existing_ids]
            else:
                ids_to_delete = []
                for vid in existing_ids:
                    doc = store.docstore.search(vid)
                    if isinstance(doc, LangChainDocument) and doc.metadata.get("document_id") == document_id:
                        ids_to_delete.append(vid)

            if not ids_to_delete:
                return 0

            # If deleting every remaining vector, remove the index cleanly
            if len(ids_to_delete) >= len(existing_ids):
                self._store = None
                self._remove_index_files_locked()
                logger.info(
                    "Deleted all %d vectors for document_id=%s; cleared empty FAISS index.",
                    len(ids_to_delete),
                    document_id,
                )
                return len(ids_to_delete)

            try:
                store.delete(ids=ids_to_delete)
                self._persist_locked()
                logger.info(
                    "Deleted %d vectors for document_id=%s (remaining=%d)",
                    len(ids_to_delete),
                    document_id,
                    self.total_vectors,
                )
                return len(ids_to_delete)
            except Exception as exc:
                logger.exception("Failed deleting vectors for document_id=%s", document_id)
                raise VectorStoreError(f"Failed to remove document vectors from FAISS: {exc}") from exc

    def similarity_search(
        self,
        query: str,
        *,
        k: int = 4,
        document_ids: list[int] | None = None,
    ) -> list[tuple[LangChainDocument, float]]:
        """Run semantic similarity search with optional document ID filtering."""
        if not query or not query.strip():
            return []

        with self._lock:
            store = self._ensure_loaded()
            if store is None or store.index.ntotal == 0:
                return []

            allowed_ids = set(document_ids) if document_ids else None
            total = int(store.index.ntotal)

            if allowed_ids is not None:
                if not allowed_ids:
                    return []
                filter_fn = lambda meta: meta.get("document_id") in allowed_ids
                results = store.similarity_search_with_score(
                    query,
                    k=k,
                    filter=filter_fn,
                    fetch_k=max(k * 10, total),
                )
            else:
                results = store.similarity_search_with_score(query, k=k)

            # Clamp inner-product cosine similarity neatly to [0.0, 1.0] for display
            normalized_results: list[tuple[LangChainDocument, float]] = []
            for doc, raw_score in results:
                score = float(raw_score)
                clamped_score = round(max(0.0, min(1.0, score)), 4)
                normalized_results.append((doc, clamped_score))
            return normalized_results

    def balanced_multi_doc_search(
        self,
        query: str,
        *,
        document_ids: list[int],
        k_per_doc: int = 3,
    ) -> list[tuple[LangChainDocument, float]]:
        """Retrieve balanced top chunks from each selected document for fair comparison."""
        combined: list[tuple[LangChainDocument, float]] = []
        for doc_id in document_ids:
            doc_hits = self.similarity_search(query, k=k_per_doc, document_ids=[doc_id])
            combined.extend(doc_hits)
        return combined

    def _persist_locked(self) -> None:
        if self._store is not None:
            self.index_dir.mkdir(parents=True, exist_ok=True)
            self._store.save_local(folder_path=str(self.index_dir))

    def _remove_index_files_locked(self) -> None:
        for file_path in (self.index_file, self.docstore_file):
            if file_path.exists():
                file_path.unlink()


_DEFAULT_VECTOR_STORE: FAISSVectorStoreManager | None = None
_STORE_INIT_LOCK = threading.Lock()


def get_vector_store() -> FAISSVectorStoreManager:
    """Return process-wide FAISSVectorStoreManager singleton."""
    global _DEFAULT_VECTOR_STORE
    with _STORE_INIT_LOCK:
        if _DEFAULT_VECTOR_STORE is None:
            _DEFAULT_VECTOR_STORE = FAISSVectorStoreManager()
        return _DEFAULT_VECTOR_STORE


def reset_vector_store_singleton() -> None:
    """Reset cached singleton (primarily for isolated test suites)."""
    global _DEFAULT_VECTOR_STORE
    with _STORE_INIT_LOCK:
        _DEFAULT_VECTOR_STORE = None
