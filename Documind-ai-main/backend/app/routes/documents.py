"""Document management, upload, search, reindexing, summarization, and comparison routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.rag.pdf_extractor import ExtractionEngine
from app.schemas.document import (
    DocumentCompareRequest,
    DocumentCompareResponse,
    DocumentDeleteResponse,
    DocumentDetailResponse,
    DocumentReindexRequest,
    DocumentResponse,
    DocumentSearchResponse,
    DocumentSummarizeRequest,
    DocumentSummaryResponse,
    DocumentUploadResponse,
)
from app.services.document_service import DocumentService, to_document_response
from app.utils.exceptions import ValidationError

router = APIRouter(prefix="/documents", tags=["Documents"])


def get_document_service() -> DocumentService:
    return DocumentService()


@router.post("/upload", response_model=DocumentUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_documents(
    files: list[UploadFile] | None = File(default=None),
    file: UploadFile | None = File(default=None),
    chunk_size: int | None = Form(default=None),
    chunk_overlap: int | None = Form(default=None),
    extraction_engine: ExtractionEngine | None = Form(default=None),
    db: Session = Depends(get_db),
    service: DocumentService = Depends(get_document_service),
) -> DocumentUploadResponse:
    """Upload one or more PDF files, validate them, extract text, chunk, and index into FAISS."""
    incoming: list[UploadFile] = []
    if files:
        incoming.extend(files)
    if file is not None:
        incoming.append(file)

    if not incoming:
        raise ValidationError(
            "Please select at least one PDF file to upload.",
            code="NO_FILES_PROVIDED",
        )

    processed_docs: list[DocumentResponse] = []
    for upload in incoming:
        content = await upload.read()
        doc = service.ingest_upload(
            db,
            filename=upload.filename,
            content_type=upload.content_type,
            content=content,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            extraction_engine=extraction_engine,
        )
        processed_docs.append(to_document_response(doc))

    indexed_count = sum(1 for d in processed_docs if d.status == "completed")
    failed_count = len(processed_docs) - indexed_count
    return DocumentUploadResponse(
        documents=processed_docs,
        total_uploaded=len(processed_docs),
        indexed_count=indexed_count,
        failed_count=failed_count,
    )


@router.get("/search", response_model=DocumentSearchResponse)
def search_documents(
    q: str = Query(..., min_length=1, max_length=500, description="Search query"),
    top_k: int = Query(default=6, ge=1, le=20),
    db: Session = Depends(get_db),
    service: DocumentService = Depends(get_document_service),
) -> DocumentSearchResponse:
    """Search uploaded documents by title/filename and semantic/keyword chunk matches."""
    return service.search_documents(db, query=q, top_k=top_k)


@router.post("/compare", response_model=DocumentCompareResponse)
def compare_documents(
    payload: DocumentCompareRequest,
    db: Session = Depends(get_db),
    service: DocumentService = Depends(get_document_service),
) -> DocumentCompareResponse:
    """Compare two or more indexed documents across retrieved semantic passages."""
    return service.compare_documents(
        db,
        document_ids=payload.document_ids,
        question=payload.question,
        top_k_per_doc=payload.top_k_per_doc,
    )


@router.get("", response_model=list[DocumentResponse])
def list_documents(
    search: str | None = Query(default=None, max_length=200),
    db: Session = Depends(get_db),
    service: DocumentService = Depends(get_document_service),
) -> list[DocumentResponse]:
    """List all uploaded documents ordered from newest to oldest."""
    docs = service.list_documents(db, search=search)
    return [to_document_response(d) for d in docs]


@router.get("/{document_id}", response_model=DocumentDetailResponse)
def get_document(
    document_id: int,
    db: Session = Depends(get_db),
    service: DocumentService = Depends(get_document_service),
) -> DocumentDetailResponse:
    """Retrieve detailed metadata and sample chunks for a single document."""
    return service.get_document_detail(db, document_id)


@router.delete("/{document_id}", response_model=DocumentDeleteResponse)
def delete_document(
    document_id: int,
    db: Session = Depends(get_db),
    service: DocumentService = Depends(get_document_service),
) -> DocumentDeleteResponse:
    """Delete a document from SQLite, FAISS vector store, and local storage."""
    deleted, removed_vectors = service.delete_document(db, document_id)
    return DocumentDeleteResponse(
        id=document_id,
        deleted=deleted,
        removed_vectors=removed_vectors,
        message=f"Deleted document {document_id} and removed {removed_vectors} vectors.",
    )


@router.post("/{document_id}/reindex", response_model=DocumentResponse)
def reindex_document(
    document_id: int,
    payload: DocumentReindexRequest,
    db: Session = Depends(get_db),
    service: DocumentService = Depends(get_document_service),
) -> DocumentResponse:
    """Re-chunk and re-index a document with updated chunk size, overlap, or extraction engine."""
    doc = service.reindex_document(
        db,
        document_id=document_id,
        chunk_size=payload.chunk_size,
        chunk_overlap=payload.chunk_overlap,
        extraction_engine=payload.extraction_engine,
    )
    return to_document_response(doc)


@router.post("/{document_id}/summarize", response_model=DocumentSummaryResponse)
def summarize_document(
    document_id: int,
    payload: DocumentSummarizeRequest = DocumentSummarizeRequest(),
    db: Session = Depends(get_db),
    service: DocumentService = Depends(get_document_service),
) -> DocumentSummaryResponse:
    """Generate or fetch a cached AI summary of an indexed PDF document."""
    doc, summary, cached = service.summarize_document(
        db,
        document_id=document_id,
        style=payload.style,
        force_refresh=payload.force_refresh,
    )
    return DocumentSummaryResponse(
        document_id=doc.id,
        document_name=doc.original_filename,
        style=payload.style,
        summary=summary,
        cached=cached,
        page_count=doc.page_count,
    )
