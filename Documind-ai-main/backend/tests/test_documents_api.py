"""Integration tests for document upload, listing, search, reindex, summarize, compare, and deletion APIs."""

from __future__ import annotations

from fastapi.testclient import TestClient

from tests.conftest import make_pdf_bytes


def test_upload_multiple_pdfs_list_detail_and_delete(api_client: TestClient) -> None:
    pdf1 = make_pdf_bytes(
        [
            "DocuMind Security Policy: All tokens must remain in environment variables.",
            "Retention schedule is 7 years for audit records.",
        ],
        title="Security Policy",
    )
    pdf2 = make_pdf_bytes(
        ["Engineering Onboarding Guide: Set up Python 3.11 and Node 24 locally."],
        title="Onboarding Guide",
    )

    upload_resp = api_client.post(
        "/api/documents/upload",
        files=[
            ("files", ("security_policy.pdf", pdf1, "application/pdf")),
            ("files", ("onboarding_guide.pdf", pdf2, "application/pdf")),
        ],
    )
    assert upload_resp.status_code == 201
    payload = upload_resp.json()
    assert payload["total_uploaded"] == 2
    assert payload["indexed_count"] == 2
    assert payload["failed_count"] == 0

    sec_doc = next(d for d in payload["documents"] if d["original_filename"] == "security_policy.pdf")
    assert sec_doc["status"] == "completed"
    assert sec_doc["page_count"] == 2
    assert sec_doc["chunk_count"] >= 2

    # List documents
    list_resp = api_client.get("/api/documents")
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 2

    # Get single document detail
    detail_resp = api_client.get(f"/api/documents/{sec_doc['id']}")
    assert detail_resp.status_code == 200
    assert len(detail_resp.json()["sample_chunks"]) >= 2

    # Search documents
    search_resp = api_client.get("/api/documents/search", params={"q": "audit records"})
    assert search_resp.status_code == 200
    assert len(search_resp.json()["chunk_hits"]) >= 1

    # Re-index with custom chunk size 1000 / overlap 200
    reindex_resp = api_client.post(
        f"/api/documents/{sec_doc['id']}/reindex",
        json={"chunk_size": 1000, "chunk_overlap": 200, "extraction_engine": "auto"},
    )
    assert reindex_resp.status_code == 200
    assert reindex_resp.json()["chunk_size"] == 1000
    assert reindex_resp.json()["chunk_overlap"] == 200

    # Delete document
    del_resp = api_client.delete(f"/api/documents/{sec_doc['id']}")
    assert del_resp.status_code == 200
    assert del_resp.json()["deleted"] is True
    assert del_resp.json()["removed_vectors"] >= 1

    assert api_client.get(f"/api/documents/{sec_doc['id']}").status_code == 404


def test_invalid_file_uploads_are_rejected(api_client: TestClient) -> None:
    # Non-PDF extension
    resp_txt = api_client.post(
        "/api/documents/upload",
        files=[("files", ("notes.txt", b"plain text content", "text/plain"))],
    )
    assert resp_txt.status_code == 400
    assert resp_txt.json()["code"] == "INVALID_FILE_TYPE"

    # Fake .pdf without %PDF- magic bytes
    resp_fake = api_client.post(
        "/api/documents/upload",
        files=[("files", ("fake.pdf", b"not really a pdf file", "application/pdf"))],
    )
    assert resp_fake.status_code == 400
    assert resp_fake.json()["code"] == "INVALID_PDF_SIGNATURE"

    # Empty 0-byte PDF
    resp_empty_bytes = api_client.post(
        "/api/documents/upload",
        files=[("files", ("zero.pdf", b"", "application/pdf"))],
    )
    assert resp_empty_bytes.status_code == 400
    assert resp_empty_bytes.json()["code"] == "EMPTY_FILE"

    # Oversized file (> 2MB in test_settings)
    oversized = b"%PDF-1.4\n" + (b"A" * (3 * 1024 * 1024))
    resp_big = api_client.post(
        "/api/documents/upload",
        files=[("files", ("huge.pdf", oversized, "application/pdf"))],
    )
    assert resp_big.status_code == 400
    assert resp_big.json()["code"] == "FILE_TOO_LARGE"


def test_empty_text_pdf_handled_gracefully(api_client: TestClient) -> None:
    blank_pdf = make_pdf_bytes(["", "   "])
    resp = api_client.post(
        "/api/documents/upload",
        files=[("files", ("scanned_blank.pdf", blank_pdf, "application/pdf"))],
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["indexed_count"] == 0
    assert data["failed_count"] == 1
    assert data["documents"][0]["status"] == "failed"
    assert "no extractable text" in data["documents"][0]["error_message"].lower()


def test_summarize_and_compare_documents(api_client: TestClient) -> None:
    doc_a = make_pdf_bytes(["Vendor Alpha charges $49 per seat with 99.9% SLA uptime."])
    doc_b = make_pdf_bytes(["Vendor Beta charges $39 per seat with 99.5% SLA uptime."])

    upload = api_client.post(
        "/api/documents/upload",
        files=[
            ("files", ("vendor_alpha.pdf", doc_a, "application/pdf")),
            ("files", ("vendor_beta.pdf", doc_b, "application/pdf")),
        ],
    ).json()
    id_a, id_b = upload["documents"][0]["id"], upload["documents"][1]["id"]

    # Summarize first call + cached second call
    sum1 = api_client.post(f"/api/documents/{id_a}/summarize", json={"style": "executive"})
    assert sum1.status_code == 200
    assert sum1.json()["cached"] is False
    sum2 = api_client.post(f"/api/documents/{id_a}/summarize", json={"style": "executive"})
    assert sum2.status_code == 200
    assert sum2.json()["cached"] is True

    # Compare both documents
    cmp_resp = api_client.post(
        "/api/documents/compare",
        json={"document_ids": [id_a, id_b], "question": "Compare pricing and SLA uptime"},
    )
    assert cmp_resp.status_code == 200
    cmp_data = cmp_resp.json()
    assert set(cmp_data["document_ids"]) == {id_a, id_b}
    assert {s["document_id"] for s in cmp_data["sources"]} == {id_a, id_b}
