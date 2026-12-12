"""Security tests: path traversal protection, input sanitization, and log secret redaction."""

from __future__ import annotations

import logging
from pathlib import Path

from fastapi.testclient import TestClient

from app.utils.file_utils import sanitize_filename, save_upload_file
from app.utils.logging_config import SensitiveDataFilter
from tests.conftest import make_pdf_bytes


def test_sanitize_filename_prevents_path_traversal(tmp_path: Path) -> None:
    cleaned = sanitize_filename("../../etc/passwd.pdf")
    assert "/" not in cleaned
    assert "\\" not in cleaned
    assert ".." not in cleaned
    assert cleaned.endswith(".pdf")

    stored_name, stored_path = save_upload_file(
        content=make_pdf_bytes(["Safe PDF"]),
        original_filename="../../evil/../../report.pdf",
        upload_dir=tmp_path,
    )
    assert stored_path.parent.resolve() == tmp_path.resolve()
    assert stored_path.exists()
    assert stored_name.endswith("_report.pdf")


def test_sensitive_data_filter_redacts_api_keys_in_logs() -> None:
    record = logging.LogRecord(
        name="test",
        level=logging.ERROR,
        pathname=__file__,
        lineno=10,
        msg="Failed auth with key sk-proj-abc123456789xyz and Bearer secretToken999",
        args=(),
        exc_info=None,
    )
    flt = SensitiveDataFilter()
    assert flt.filter(record) is True
    assert "abc123456789xyz" not in record.msg
    assert "secretToken999" not in record.msg
    assert "sk-***REDACTED***" in record.msg


def test_whitespace_only_chat_message_rejected(api_client: TestClient) -> None:
    resp = api_client.post("/api/chat", json={"message": "    "})
    assert resp.status_code == 400
    assert resp.json()["code"] == "EMPTY_QUESTION"
