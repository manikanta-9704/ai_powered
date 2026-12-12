"""Document ingestion, indexing, search, summarization, and comparison service."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.models.document import Document, DocumentChunk
from app.rag.chunker import chunk_extraction_result, validate_chunk_config
from app.rag.pdf_extractor import ExtractionEngine, extract_pdf_content
from app.rag.retriever import format_context_for_prompt, hits_to_citations, retrieve_relevant_chunks
from app.rag.vector_store import FAISSVectorStoreManager, get_vector_store
from app.schemas.document import (
    DocumentChunkPreview,
    DocumentCompareResponse,
    DocumentDetailResponse,
    DocumentResponse,
    DocumentSearchHit,
    DocumentSearchResponse,
    SourceCitation,
)
from app.services.llm_service import LLMService
from app.utils.exceptions import NotFoundError, PDFExtractionError, ValidationError
from app.utils.file_utils import delete_stored_file, save_upload_file, validate_pdf_upload

logger = logging.getLogger(__name__)


def to_document_response(doc: Document) -> DocumentResponse:
    """Convert a Document ORM object to a DocumentResponse schema."""
    return DocumentResponse(
        id=doc.id,
        original_filename=doc.original_filename,
        file_size_bytes=doc.file_size_bytes,
        title=doc.title,
        author=doc.author,
        page_count=doc.page_count,
        chunk_count=doc.chunk_count,
        char_count=doc.char_count,
        chunk_size=doc.chunk_size,
        chunk_overlap=doc.chunk_overlap,
        extraction_engine=doc.extraction_engine,
        status=doc.status,
        error_message=doc.error_message,
        has_summary=bool(doc.summary_cache),
        created_at=doc.created_at,
        updated_at=doc.updated_at,
    )


class DocumentService:
    """Coordinates PDF upload, extraction, chunking, FAISS indexing, search, and analysis."""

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

    def ingest_upload(
        self,
        db: Session,
        *,
        filename: str | None,
        content_type: str | None,
        content: bytes,
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
        extraction_engine: ExtractionEngine | None = None,
    ) -> Document:
        """Validate, save, extract, chunk, and index a single uploaded PDF document."""
        original_name = validate_pdf_upload(
            filename=filename,
            content_type=content_type,
            content=content,
            max_size_bytes=self.settings.max_file_size_bytes,
        )

        resolved_chunk_size = chunk_size or self.settings.default_chunk_size
        resolved_overlap = (
            self.settings.default_chunk_overlap if chunk_overlap is None else chunk_overlap
        )
        resolved_engine: ExtractionEngine = extraction_engine or self.settings.default_extraction_engine
        validate_chunk_config(resolved_chunk_size, resolved_overlap)

        stored_filename, saved_path = save_upload_file(
            content=content,
            original_filename=original_name,
            upload_dir=self.settings.upload_path,
        )

        document = Document(
            original_filename=original_name,
            stored_filename=stored_filename,
            file_path=str(saved_path),
            file_size_bytes=len(content),
            content_type=content_type or "application/pdf",
            chunk_size=resolved_chunk_size,
            chunk_overlap=resolved_overlap,
            extraction_engine=resolved_engine,
            status="processing",
        )
        db.add(document)
        db.commit()
        db.refresh(document)

        return self._process_and_index_document(
            db=db,
            document=document,
            chunk_size=resolved_chunk_size,
            chunk_overlap=resolved_overlap,
            extraction_engine=resolved_engine,
        )

    def _process_and_index_document(
        self,
        *,
        db: Session,
        document: Document,
        chunk_size: int,
        chunk_overlap: int,
        extraction_engine: ExtractionEngine,
    ) -> Document:
        try:
            extraction = extract_pdf_content(document.file_path, engine=extraction_engine)
            chunks = chunk_extraction_result(
                extraction=extraction,
                document_id=document.id,
                filename=document.original_filename,
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap,
            )

            if not chunks:
                raise PDFExtractionError(
                    f"PDF '{document.original_filename}' produced no usable text chunks."
                )

            vector_ids = self.vector_store.add_chunks(chunks)

            chunk_rows = [
                DocumentChunk(
                    document_id=document.id,
                    vector_id=vector_id,
                    chunk_index=int(chunk.metadata["chunk_index"]),
                    page_number=int(chunk.metadata["page_number"]),
                    char_count=len(chunk.page_content),
                    content=chunk.page_content,
                    metadata_json=json.dumps(chunk.metadata),
                )
                for chunk, vector_id in zip(chunks, vector_ids, strict=True)
            ]
            db.add_all(chunk_rows)

            document.title = extraction.title
            document.author = extraction.author
            document.page_count = extraction.page_count
            document.chunk_count = len(chunk_rows)
            document.char_count = sum(c.char_count for c in chunk_rows)
            document.chunk_size = chunk_size
            document.chunk_overlap = chunk_overlap
            document.extraction_engine = extraction_engine
            document.status = "completed"
            document.error_message = None

            db.commit()
            db.refresh(document)
            logger.info(
                "Successfully indexed document id=%s '%s' (%d pages, %d chunks).",
                document.id,
                document.original_filename,
                document.page_count,
                document.chunk_count,
            )
            return document

        except PDFExtractionError as exc:
            document.status = "failed"
            document.error_message = exc.message
            document.page_count = 0
            document.chunk_count = 0
            document.char_count = 0
            db.commit()
            db.refresh(document)
            logger.warning(
                "Document id=%s '%s' failed extraction: %s",
                document.id,
                document.original_filename,
                exc.message,
            )
            return document

        except Exception as exc:
            # Clean up partial vectors if FAISS succeeded before DB commit failed
            try:
                self.vector_store.delete_document_vectors(document.id)
            except Exception:
                logger.warning("Cleanup of partial vectors failed for document id=%s", document.id)

            document.status = "failed"
            document.error_message = f"Indexing failed: {exc}"
            db.commit()
            db.refresh(document)
            logger.exception("Unexpected error indexing document id=%s", document.id)
            return document

    def list_documents(self, db: Session, *, search: str | None = None) -> list[Document]:
        stmt = select(Document).order_by(Document.created_at.desc(), Document.id.desc())
        if search and search.strip():
            term = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    Document.original_filename.ilike(term),
                    Document.title.ilike(term),
                )
            )
        return list(db.scalars(stmt).all())

    def get_document(self, db: Session, document_id: int) -> Document:
        document = db.get(Document, document_id)
        if document is None:
            raise NotFoundError(
                f"Document with id {document_id} was not found.",
                code="DOCUMENT_NOT_FOUND",
            )
        return document

    def get_document_detail(self, db: Session, document_id: int) -> DocumentDetailResponse:
        document = self.get_document(db, document_id)
        chunks_stmt = (
            select(DocumentChunk)
            .where(DocumentChunk.document_id == document_id)
            .order_by(DocumentChunk.chunk_index.asc())
            .limit(8)
        )
        preview_chunks = list(db.scalars(chunks_stmt).all())
        base = to_document_response(document)
        return DocumentDetailResponse(
            **base.model_dump(),
            sample_chunks=[DocumentChunkPreview.model_validate(c) for c in preview_chunks],
        )

    def delete_document(self, db: Session, document_id: int) -> tuple[bool, int]:
        document = self.get_document(db, document_id)
        vector_ids = [chunk.vector_id for chunk in document.chunks]
        removed_vectors = self.vector_store.delete_document_vectors(
            document_id=document.id,
            vector_ids=vector_ids,
        )
        delete_stored_file(document.file_path, upload_dir=self.settings.upload_path)
        db.delete(document)
        db.commit()
        logger.info("Deleted document id=%s (removed_vectors=%d).", document_id, removed_vectors)
        return True, removed_vectors

    def reindex_document(
        self,
        db: Session,
        *,
        document_id: int,
        chunk_size: int,
        chunk_overlap: int,
        extraction_engine: ExtractionEngine = "auto",
    ) -> Document:
        document = self.get_document(db, document_id)
        validate_chunk_config(chunk_size, chunk_overlap)

        if not Path(document.file_path).exists():
            raise NotFoundError(
                f"Source PDF file for document '{document.original_filename}' is missing on disk.",
                code="SOURCE_FILE_MISSING",
            )

        vector_ids = [chunk.vector_id for chunk in document.chunks]
        self.vector_store.delete_document_vectors(document.id, vector_ids=vector_ids)
        db.query(DocumentChunk).filter(DocumentChunk.document_id == document.id).delete()
        document.summary_cache = None
        document.status = "processing"
        db.commit()

        return self._process_and_index_document(
            db=db,
            document=document,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            extraction_engine=extraction_engine,
        )

    def summarize_document(
        self,
        db: Session,
        *,
        document_id: int,
        style: str = "executive",
        force_refresh: bool = False,
    ) -> tuple[Document, str, bool]:
        document = self.get_document(db, document_id)
        if document.status != "completed":
            raise ValidationError(
                f"Document '{document.original_filename}' is not ready for summarization (status={document.status}).",
                code="DOCUMENT_NOT_READY",
            )

        cached_map: dict[str, str] = {}
        if document.summary_cache:
            try:
                loaded = json.loads(document.summary_cache)
                if isinstance(loaded, dict):
                    cached_map = loaded
            except json.JSONDecodeError:
                cached_map = {}

        if not force_refresh and style in cached_map:
            return document, cached_map[style], True

        chunks = list(
            db.scalars(
                select(DocumentChunk)
                .where(DocumentChunk.document_id == document.id)
                .order_by(DocumentChunk.chunk_index.asc())
            ).all()
        )
        if not chunks:
            raise ValidationError(
                f"No text chunks available for '{document.original_filename}'.",
                code="NO_CHUNKS_AVAILABLE",
            )

        # Sample evenly across the document so long PDFs cover beginning, middle, and conclusion
        max_chunks = 18
        if len(chunks) > max_chunks:
            step = (len(chunks) - 1) / (max_chunks - 1)
            indices = sorted({round(i * step) for i in range(max_chunks)})
            sampled = [chunks[i] for i in indices]
        else:
            sampled = chunks

        excerpts = "\n\n---\n\n".join(
            f"[Page {chunk.page_number} | Chunk {chunk.chunk_index}]\n{chunk.content}"
            for chunk in sampled
        )

        summary = self.llm_service.summarize_document(
            document_name=document.original_filename,
            excerpts=excerpts,
            style=style,
        )
        cached_map[style] = summary
        document.summary_cache = json.dumps(cached_map)
        db.commit()
        db.refresh(document)
        return document, summary, False

    def compare_documents(
        self,
        db: Session,
        *,
        document_ids: list[int],
        question: str | None = None,
        top_k_per_doc: int = 3,
    ) -> DocumentCompareResponse:
        unique_ids = list(dict.fromkeys(document_ids))
        if len(unique_ids) < 2:
            raise ValidationError(
                "Please select at least 2 distinct documents to compare.",
                code="INVALID_COMPARE_SELECTION",
            )

        docs: list[Document] = []
        for doc_id in unique_ids:
            doc = self.get_document(db, doc_id)
            if doc.status != "completed":
                raise ValidationError(
                    f"Document '{doc.original_filename}' is not ready (status={doc.status}).",
                    code="DOCUMENT_NOT_READY",
                )
            docs.append(doc)

        effective_question = (
            question.strip()
            if question and question.strip()
            else "Compare the main topics, key findings, methodologies, differences, and conclusions across these documents."
        )

        # Ensure API key check before running comparison generation
        self.llm_service.ensure_configured()

        hits = retrieve_relevant_chunks(
            vector_store=self.vector_store,
            query=effective_question,
            top_k=top_k_per_doc * len(unique_ids),
            document_ids=unique_ids,
            compare_mode=True,
        )
        context = format_context_for_prompt(hits)
        comparison = self.llm_service.generate_rag_answer(
            question=effective_question,
            context=context,
            history=(),
            compare_mode=True,
        )
        sources: list[SourceCitation] = hits_to_citations(hits)

        return DocumentCompareResponse(
            document_ids=unique_ids,
            document_names=[d.original_filename for d in docs],
            question=effective_question,
            comparison=comparison,
            sources=sources,
        )

    def search_documents(
        self,
        db: Session,
        *,
        query: str,
        top_k: int = 6,
    ) -> DocumentSearchResponse:
        clean_query = query.strip()
        if not clean_query:
            raise ValidationError("Search query cannot be empty.", code="EMPTY_SEARCH_QUERY")

        matching_docs = self.list_documents(db, search=clean_query)
        semantic_hits = self.vector_store.similarity_search(clean_query, k=top_k)

        chunk_hits: list[DocumentSearchHit] = []
        seen_keys: set[tuple[int, int]] = set()
        for doc, score in semantic_hits:
            meta = doc.metadata or {}
            doc_id = int(meta.get("document_id", 0))
            chunk_idx = int(meta.get("chunk_index", 0))
            seen_keys.add((doc_id, chunk_idx))
            text = doc.page_content.strip()
            snippet = text[:240] + ("..." if len(text) > 240 else "")
            chunk_hits.append(
                DocumentSearchHit(
                    document_id=doc_id,
                    document_name=str(meta.get("filename", "Unknown Document")),
                    page_number=int(meta.get("page_number", 1)),
                    chunk_index=chunk_idx,
                    score=score,
                    snippet=snippet,
                    match_type="semantic",
                )
            )

        # Also check exact SQL keyword matches that might complement semantic search
        keyword_rows = list(
            db.scalars(
                select(DocumentChunk)
                .where(DocumentChunk.content.ilike(f"%{clean_query}%"))
                .limit(top_k)
            ).all()
        )
        for row in keyword_rows:
            key = (row.document_id, row.chunk_index)
            if key in seen_keys:
                continue
            seen_keys.add(key)
            doc_name = row.document.original_filename if row.document else "Unknown Document"
            snippet = row.content[:240] + ("..." if len(row.content) > 240 else "")
            chunk_hits.append(
                DocumentSearchHit(
                    document_id=row.document_id,
                    document_name=doc_name,
                    page_number=row.page_number,
                    chunk_index=row.chunk_index,
                    score=1.0,
                    snippet=snippet,
                    match_type="keyword",
                )
            )

        return DocumentSearchResponse(
            query=clean_query,
            matching_documents=[to_document_response(d) for d in matching_docs],
            chunk_hits=chunk_hits[:top_k],
        )
