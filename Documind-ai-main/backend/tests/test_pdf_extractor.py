"""Tests for PDF text extraction using PyMuPDF, PDFPlumber, and error cases."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.rag.pdf_extractor import extract_pdf_content
from app.utils.exceptions import PDFExtractionError
from tests.conftest import make_pdf_bytes


def test_extract_multipage_pdf_preserves_pages_and_metadata(tmp_path: Path) -> None:
    pdf_path = tmp_path / "sample.pdf"
    pdf_bytes = make_pdf_bytes(
        [
            "Page one introduces the DocuMind RAG architecture.",
            "Page two describes FAISS vector similarity retrieval.",
            "Page three covers security and validation.",
        ],
        title="DocuMind Whitepaper",
        author="Engineering Team",
    )
    pdf_path.write_bytes(pdf_bytes)

    result = extract_pdf_content(pdf_path, engine="auto")
    assert result.page_count == 3
    assert result.title == "DocuMind Whitepaper"
    assert result.author == "Engineering Team"
    assert [p.page_number for p in result.pages] == [1, 2, 3]
    assert "DocuMind RAG architecture" in result.pages[0].text
    assert "FAISS vector similarity" in result.pages[1].text


def test_extract_with_pdfplumber_engine(tmp_path: Path) -> None:
    pdf_path = tmp_path / "plumber.pdf"
    pdf_path.write_bytes(
        make_pdf_bytes(["Quarterly Revenue: Q1 $1.2M, Q2 $1.5M."])
    )
    result = extract_pdf_content(pdf_path, engine="pdfplumber")
    assert result.page_count == 1
    assert result.pages[0].extraction_method == "pdfplumber"
    assert "Quarterly Revenue" in result.pages[0].text


def test_extract_empty_text_pdf_raises_extraction_error(tmp_path: Path) -> None:
    pdf_path = tmp_path / "blank.pdf"
    pdf_path.write_bytes(make_pdf_bytes(["   ", ""]))

    with pytest.raises(PDFExtractionError, match="no extractable text"):
        extract_pdf_content(pdf_path, engine="auto")


def test_extract_corrupted_pdf_raises_extraction_error(tmp_path: Path) -> None:
    bad_pdf = tmp_path / "corrupted.pdf"
    bad_pdf.write_bytes(b"%PDF-1.4\nthis is corrupted garbage bytes without xref")

    with pytest.raises(PDFExtractionError, match="Corrupted or unreadable"):
        extract_pdf_content(bad_pdf, engine="auto")
