"""Chunking parameter experimentation script for DocuMind (500/800/1000 x 100/150/200)."""

from __future__ import annotations

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.rag.chunker import (
    CHUNK_OVERLAP_PRESETS,
    CHUNK_SIZE_PRESETS,
    chunk_extraction_result,
    compute_chunking_stats,
)
from app.rag.pdf_extractor import ExtractedPage, PDFExtractionResult, extract_pdf_content


def run_experiment(pdf_path: Path | None = None) -> None:
    """Compare chunk count, average size, and boundary overhead across preset combinations."""
    if pdf_path is not None and pdf_path.exists():
        extraction = extract_pdf_content(pdf_path, engine="auto")
        source_name = pdf_path.name
    else:
        sample_paragraph = (
            "Retrieval-Augmented Generation (RAG) combines dense semantic vector retrieval "
            "with grounded large language model synthesis to eliminate hallucinations. "
            "When documents are split into chunks, smaller chunk sizes increase retrieval "
            "precision for targeted factoid questions, while larger chunks preserve broader "
            "argument structure and cross-sentence context. Overlap prevents critical facts "
            "at chunk boundaries from being severed across neighboring vectors. "
            "In production PDF workflows, PyMuPDF extracts text efficiently while PDFPlumber "
            "handles complex tables and fallback layouts. "
        ) * 3
        sample_text = "\n\n".join([sample_paragraph.strip()] * 4)
        extraction = PDFExtractionResult(
            pages=[
                ExtractedPage(page_number=1, text=sample_text, extraction_method="sample"),
                ExtractedPage(page_number=2, text=sample_text, extraction_method="sample"),
            ],
            page_count=2,
        )
        source_name = "synthetic_sample.pdf"

    print(f"Chunking Experiment on: {source_name} ({extraction.page_count} pages)")
    print(f"{'Chunk Size':>10} | {'Overlap':>7} | {'Chunks':>6} | {'Avg Chars':>9} | {'Min':>5} | {'Max':>5}")
    print("-" * 58)

    for size in CHUNK_SIZE_PRESETS:
        for overlap in CHUNK_OVERLAP_PRESETS:
            chunks = chunk_extraction_result(
                extraction=extraction,
                document_id=1,
                filename=source_name,
                chunk_size=size,
                chunk_overlap=overlap,
            )
            stats = compute_chunking_stats(chunks, chunk_size=size, chunk_overlap=overlap)
            print(
                f"{stats.chunk_size:>10} | {stats.chunk_overlap:>7} | "
                f"{stats.chunk_count:>6} | {stats.avg_chunk_chars:>9.1f} | "
                f"{stats.min_chunk_chars:>5} | {stats.max_chunk_chars:>5}"
            )


if __name__ == "__main__":
    arg_path = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    run_experiment(arg_path)
