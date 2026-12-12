"""HuggingFace Sentence Transformers embedding provider for LangChain and FAISS."""

from __future__ import annotations

import logging
import threading
from functools import lru_cache
from typing import TYPE_CHECKING

from langchain_core.embeddings import Embeddings

from app.config import get_settings

if TYPE_CHECKING:
    from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)
_MODEL_LOAD_LOCK = threading.Lock()


class DocuMindEmbeddings(Embeddings):
    """LangChain-compatible SentenceTransformer wrapper with normalized vectors."""

    def __init__(
        self,
        model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
        batch_size: int = 32,
    ) -> None:
        from sentence_transformers import SentenceTransformer

        self.model_name = model_name
        self.batch_size = batch_size
        logger.info("Loading HuggingFace SentenceTransformer model: %s", model_name)
        self._model: SentenceTransformer = SentenceTransformer(model_name)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        vectors = self._model.encode(
            texts,
            batch_size=self.batch_size,
            show_progress_bar=False,
            normalize_embeddings=True,
        )
        return vectors.tolist()

    def embed_query(self, text: str) -> list[float]:
        vector = self._model.encode(
            text,
            show_progress_bar=False,
            normalize_embeddings=True,
        )
        return vector.tolist()


@lru_cache(maxsize=2)
def get_embedding_model(model_name: str | None = None) -> DocuMindEmbeddings:
    """Thread-safe cached singleton for the configured SentenceTransformer model."""
    resolved_name = model_name or get_settings().embedding_model
    with _MODEL_LOAD_LOCK:
        return DocuMindEmbeddings(model_name=resolved_name)
