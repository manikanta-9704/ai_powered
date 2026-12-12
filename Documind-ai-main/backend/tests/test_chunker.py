"""Tests for text cleaning and RecursiveCharacterTextSplitter chunk configurations."""

from __future__ import annotations

import pytest

from app.rag.chunker import (
    CHUNK_OVERLAP_PRESETS,
    CHUNK_SIZE_PRESETS,
    chunk_extraction_result,
    compute_chunking_stats,
)
from app.rag.pdf_extractor import ExtractedPage, PDFExtractionResult
from app.rag.text_cleaner import clean_extracted_text
from app.utils.exceptions import ValidationError


def test_text_cleaner_fixes_hyphen_linebreaks_and_whitespace() -> None:
    raw = "Retrieval-augmented genera-\ntion uses   semantic   search.\n\n\n\nNext paragraph.\x00"
    cleaned = clean_extracted_text(raw)
    assert "generation uses semantic search." in cleaned
    assert "\x00" not in cleaned
    assert "\n\n\n" not in cleaned


@pytest.mark.parametrize("chunk_size", CHUNK_SIZE_PRESETS)
@pytest.mark.parametrize("chunk_overlap", CHUNK_OVERLAP_PRESETS)
def test_chunk_generation_across_preset_experiments(
    chunk_size: int, chunk_overlap: int
) -> None:
    long_page_1 = ("DocuMind indexes PDF paragraphs into FAISS vectors. " * 45).strip()
    long_page_2 = ("LangChain RecursiveCharacterTextSplitter preserves context overlap. " * 40).strip()
    extraction = PDFExtractionResult(
        pages=[
            ExtractedPage(page_number=1, text=long_page_1, extraction_method="pymupdf"),
            ExtractedPage(page_number=2, text=long_page_2, extraction_method="pymupdf"),
        ],
        page_count=2,
    )

    chunks = chunk_extraction_result(
        extraction=extraction,
        document_id=42,
        filename="experiment.pdf",
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    assert len(chunks) >= 2
    for idx, chunk in enumerate(chunks):
        assert len(chunk.page_content) <= chunk_size
        assert chunk.metadata["document_id"] == 42
        assert chunk.metadata["filename"] == "experiment.pdf"
        assert chunk.metadata["chunk_index"] == idx
        assert chunk.metadata["page_number"] in (1, 2)
        assert chunk.metadata["chunk_size"] == chunk_size
        assert chunk.metadata["chunk_overlap"] == chunk_overlap

    stats = compute_chunking_stats(
        chunks, chunk_size=chunk_size, chunk_overlap=chunk_overlap
    )
    assert stats.chunk_count == len(chunks)
    assert stats.max_chunk_chars <= chunk_size


def test_invalid_chunk_overlap_raises_validation_error() -> None:
    extraction = PDFExtractionResult(
        pages=[ExtractedPage(page_number=1, text="Hello world", extraction_method="pymupdf")],
        page_count=1,
    )
    with pytest.raises(ValidationError):
        chunk_extraction_result(
            extraction=extraction,
            document_id=1,
            filename="bad.pdf",
            chunk_size=500,
            chunk_overlap=500,
        )
