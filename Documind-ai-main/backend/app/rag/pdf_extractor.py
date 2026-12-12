"""PDF text and metadata extraction using PyMuPDF and PDFPlumber."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

import pymupdf
import pdfplumber

from app.utils.exceptions import PDFExtractionError

logger = logging.getLogger(__name__)

ExtractionEngine = Literal["auto", "pymupdf", "pdfplumber"]


@dataclass(slots=True)
class ExtractedPage:
    """Extracted text content and metadata for a single PDF page (1-indexed)."""

    page_number: int
    text: str
    extraction_method: str
    table_count: int = 0


@dataclass(slots=True)
class PDFExtractionResult:
    """Structured extraction output across all pages of a PDF document."""

    pages: list[ExtractedPage] = field(default_factory=list)
    page_count: int = 0
    title: str | None = None
    author: str | None = None
    engine_used: str = "auto"

    @property
    def total_characters(self) -> int:
        return sum(len(page.text.strip()) for page in self.pages)


def _format_table_rows(table: list[list[str | None]]) -> str:
    """Convert a pdfplumber table matrix into readable pipe-delimited rows."""
    formatted_lines: list[str] = []
    for row in table:
        if not row:
            continue
        cells = [(cell or "").replace("\n", " ").strip() for cell in row]
        if any(cells):
            formatted_lines.append(" | ".join(cells))
    return "\n".join(formatted_lines)


def _extract_page_with_pdfplumber(plumber_page: pdfplumber.page.Page) -> tuple[str, int]:
    """Extract text and structured tables from a single pdfplumber page."""
    raw_text = (plumber_page.extract_text() or "").strip()
    tables = plumber_page.extract_tables() or []
    table_blocks: list[str] = []
    for table in tables:
        rendered = _format_table_rows(table)
        if rendered:
            table_blocks.append(rendered)

    if table_blocks and not raw_text:
        combined = "\n\n".join(table_blocks)
    elif table_blocks:
        # Append table text if it contains rows not already captured verbatim
        extra_tables = [
            block for block in table_blocks if block.splitlines()[0][:24] not in raw_text
        ]
        combined = f"{raw_text}\n\n" + "\n\n".join(extra_tables) if extra_tables else raw_text
    else:
        combined = raw_text

    return combined.strip(), len(table_blocks)


def extract_pdf_content(
    file_path: str | Path,
    engine: ExtractionEngine = "auto",
) -> PDFExtractionResult:
    """Extract page-level text and document metadata from a PDF file.

    In `auto` mode, PyMuPDF runs as the fast primary extractor and PDFPlumber
    acts as a fallback for sparse/complex pages and structured table extraction.
    """
    path = Path(file_path)
    if not path.exists() or not path.is_file():
        raise PDFExtractionError(f"PDF file not found at path: {path.name}")

    pages: list[ExtractedPage] = []
    title: str | None = None
    author: str | None = None
    page_count = 0

    try:
        if engine == "pdfplumber":
            with pymupdf.open(path) as meta_doc:
                meta = meta_doc.metadata or {}
                title = (meta.get("title") or "").strip() or None
                author = (meta.get("author") or "").strip() or None

            with pdfplumber.open(path) as pdf:
                page_count = len(pdf.pages)
                for idx, plumber_page in enumerate(pdf.pages, start=1):
                    text, table_count = _extract_page_with_pdfplumber(plumber_page)
                    pages.append(
                        ExtractedPage(
                            page_number=idx,
                            text=text,
                            extraction_method="pdfplumber",
                            table_count=table_count,
                        )
                    )
        else:
            with pymupdf.open(path) as doc:
                if doc.needs_pass:
                    raise PDFExtractionError(
                        "Password-protected PDFs are not supported. Please upload an unlocked PDF."
                    )
                page_count = len(doc)
                meta = doc.metadata or {}
                title = (meta.get("title") or "").strip() or None
                author = (meta.get("author") or "").strip() or None

                sparse_page_indices: list[int] = []
                for idx, page in enumerate(doc, start=1):
                    page_text = (page.get_text("text") or "").strip()
                    pages.append(
                        ExtractedPage(
                            page_number=idx,
                            text=page_text,
                            extraction_method="pymupdf",
                        )
                    )
                    if engine == "auto" and len(page_text) < 40:
                        sparse_page_indices.append(idx)

            # Use PDFPlumber fallback on pages where PyMuPDF extracted minimal text
            if engine == "auto" and sparse_page_indices and page_count > 0:
                try:
                    with pdfplumber.open(path) as pdf:
                        for page_num in sparse_page_indices:
                            if 1 <= page_num <= len(pdf.pages):
                                fallback_text, table_count = _extract_page_with_pdfplumber(
                                    pdf.pages[page_num - 1]
                                )
                                if len(fallback_text) > len(pages[page_num - 1].text):
                                    pages[page_num - 1] = ExtractedPage(
                                        page_number=page_num,
                                        text=fallback_text,
                                        extraction_method="pdfplumber_fallback",
                                        table_count=table_count,
                                    )
                except Exception as exc:
                    logger.warning(
                        "PDFPlumber fallback skipped for %s due to parser error: %s",
                        path.name,
                        exc,
                    )

    except PDFExtractionError:
        raise
    except Exception as exc:
        logger.warning("Failed to extract PDF '%s': %s", path.name, exc)
        raise PDFExtractionError(
            f"Corrupted or unreadable PDF file '{path.name}'. Please verify the file is a valid PDF."
        ) from exc

    if page_count == 0:
        raise PDFExtractionError(f"PDF '{path.name}' contains 0 pages.")

    total_chars = sum(len(p.text.strip()) for p in pages)
    if total_chars == 0:
        raise PDFExtractionError(
            f"PDF '{path.name}' contains no extractable text (it may be blank or scanned without OCR)."
        )

    return PDFExtractionResult(
        pages=pages,
        page_count=page_count,
        title=title,
        author=author,
        engine_used=engine,
    )
