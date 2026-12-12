"""Safe file validation, sanitization, storage, and deletion helpers."""

from __future__ import annotations

import re
from pathlib import Path
from uuid import uuid4

from app.utils.exceptions import ValidationError

ALLOWED_EXTENSIONS = {".pdf"}
ALLOWED_CONTENT_TYPES = {
    "application/pdf",
    "application/x-pdf",
    "application/octet-stream",
    "",
}
PDF_MAGIC_SIGNATURE = b"%PDF-"
_UNSAFE_FILENAME_CHARS = re.compile(r"[^A-Za-z0-9._-]+")


def sanitize_filename(filename: str) -> str:
    """Normalize an uploaded filename to prevent path traversal and invalid OS chars."""
    base_name = Path(filename or "document.pdf").name.strip()
    if not base_name:
        base_name = "document.pdf"
    cleaned = _UNSAFE_FILENAME_CHARS.sub("_", base_name).strip("._")
    if not cleaned:
        cleaned = "document"
    if not cleaned.lower().endswith(".pdf"):
        cleaned = f"{cleaned}.pdf"
    if len(cleaned) > 120:
        stem = cleaned[:-4][:112]
        cleaned = f"{stem}.pdf"
    return cleaned


def validate_pdf_upload(
    *,
    filename: str | None,
    content_type: str | None,
    content: bytes,
    max_size_bytes: int,
) -> str:
    """Validate file extension, MIME type, byte size, and PDF magic header."""
    if not filename or not filename.strip():
        raise ValidationError("Uploaded file is missing a filename.", code="INVALID_FILENAME")

    original_name = Path(filename).name
    suffix = Path(original_name).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise ValidationError(
            f"Unsupported file type for '{original_name}'. Only PDF (.pdf) files are allowed.",
            code="INVALID_FILE_TYPE",
        )

    normalized_ct = (content_type or "").split(";")[0].strip().lower()
    if normalized_ct and normalized_ct not in ALLOWED_CONTENT_TYPES:
        raise ValidationError(
            f"Invalid content type '{normalized_ct}' for '{original_name}'. Expected application/pdf.",
            code="INVALID_CONTENT_TYPE",
        )

    if not content:
        raise ValidationError(
            f"Uploaded file '{original_name}' is empty (0 bytes).",
            code="EMPTY_FILE",
        )

    if len(content) > max_size_bytes:
        max_mb = max_size_bytes / (1024 * 1024)
        raise ValidationError(
            f"File '{original_name}' exceeds the maximum allowed size of {max_mb:.0f} MB.",
            code="FILE_TOO_LARGE",
        )

    # Check PDF magic bytes within the first 1024 bytes per PDF specification
    if PDF_MAGIC_SIGNATURE not in content[:1024]:
        raise ValidationError(
            f"File '{original_name}' does not have a valid PDF signature (%PDF-).",
            code="INVALID_PDF_SIGNATURE",
        )

    return original_name


def save_upload_file(content: bytes, original_filename: str, upload_dir: Path) -> tuple[str, Path]:
    """Safely persist uploaded PDF bytes inside upload_dir with a unique prefix."""
    upload_dir.mkdir(parents=True, exist_ok=True)
    safe_name = sanitize_filename(original_filename)
    stored_filename = f"{uuid4().hex}_{safe_name}"
    resolved_dir = upload_dir.resolve()
    target_path = (resolved_dir / stored_filename).resolve()

    if target_path.parent != resolved_dir:
        raise ValidationError("Invalid file storage path.", code="INVALID_PATH")

    target_path.write_bytes(content)
    return stored_filename, target_path


def delete_stored_file(file_path: str | Path, upload_dir: Path | None = None) -> bool:
    """Delete a stored upload file safely if it exists."""
    if not file_path:
        return False
    target = Path(file_path).resolve()
    if upload_dir is not None:
        resolved_dir = upload_dir.resolve()
        if resolved_dir not in target.parents:
            return False
    if target.exists() and target.is_file():
        target.unlink()
        return True
    return False
