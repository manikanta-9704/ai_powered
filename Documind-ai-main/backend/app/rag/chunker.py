"""Document text chunking using LangChain RecursiveCharacterTextSplitter."""

from __future__ import annotations

from dataclasses import dataclass

from langchain_core.documents import Document as LangChainDocument
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.rag.pdf_extractor import PDFExtractionResult
from app.rag.text_cleaner import clean_extracted_text
from app.utils.exceptions import ValidationError

CHUNK_SIZE_PRESETS = (500, 800, 1000)
CHUNK_OVERLAP_PRESETS = (100, 150, 200)


@dataclass(slots=True)
class ChunkingStats:
    """Summary metrics for a chunked document (useful for tuning experiments)."""

    chunk_count: int
    total_chars: int
    avg_chunk_chars: float
    min_chunk_chars: int
    max_chunk_chars: int
    chunk_size: int
    chunk_overlap: int


def validate_chunk_config(chunk_size: int, chunk_overlap: int) -> None:
    """Ensure chunk size and overlap parameters are sensible."""
    if chunk_size < 100 or chunk_size > 4000:
        raise ValidationError(
            "chunk_size must be between 100 and 4000 characters.",
            code="INVALID_CHUNK_SIZE",
        )
    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValidationError(
            "chunk_overlap must be non-negative and strictly less than chunk_size.",
            code="INVALID_CHUNK_OVERLAP",
        )


def chunk_extraction_result(
    *,
    extraction: PDFExtractionResult,
    document_id: int,
    filename: str,
    chunk_size: int = 800,
    chunk_overlap: int = 150,
) -> list[LangChainDocument]:
    """Clean extracted PDF pages and split them into metadata-rich LangChain chunks."""
    validate_chunk_config(chunk_size, chunk_overlap)

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", "? ", "! ", "; ", ", ", " ", ""],
        length_function=len,
        is_separator_regex=False,
    )

    all_chunks: list[LangChainDocument] = []
    running_chunk_idx = 0

    for page in extraction.pages:
        cleaned_text = clean_extracted_text(page.text)
        if not cleaned_text:
            continue

        page_splits = splitter.split_text(cleaned_text)
        for split_text in page_splits:
            chunk_text = split_text.strip()
            if not chunk_text:
                continue

            vector_id = f"doc_{document_id}_chunk_{running_chunk_idx}"
            metadata = {
                "vector_id": vector_id,
                "document_id": document_id,
                "filename": filename,
                "page_number": page.page_number,
                "chunk_index": running_chunk_idx,
                "char_count": len(chunk_text),
                "chunk_size": chunk_size,
                "chunk_overlap": chunk_overlap,
                "extraction_method": page.extraction_method,
            }
            all_chunks.append(
                LangChainDocument(page_content=chunk_text, metadata=metadata)
            )
            running_chunk_idx += 1

    return all_chunks


def compute_chunking_stats(
    chunks: list[LangChainDocument],
    *,
    chunk_size: int,
    chunk_overlap: int,
) -> ChunkingStats:
    """Compute distribution metrics for generated chunks."""
    if not chunks:
        return ChunkingStats(
            chunk_count=0,
            total_chars=0,
            avg_chunk_chars=0.0,
            min_chunk_chars=0,
            max_chunk_chars=0,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )
    lengths = [len(c.page_content) for c in chunks]
    total = sum(lengths)
    return ChunkingStats(
        chunk_count=len(chunks),
        total_chars=total,
        avg_chunk_chars=round(total / len(chunks), 2),
        min_chunk_chars=min(lengths),
        max_chunk_chars=max(lengths),
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
