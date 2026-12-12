"""Custom exception types and FastAPI error handlers for DocuMind."""

from __future__ import annotations

import logging
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)


class DocuMindError(Exception):
    """Base application exception carrying HTTP status and machine-readable code."""

    def __init__(
        self,
        message: str,
        *,
        code: str = "DOCUMIND_ERROR",
        status_code: int = 500,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code


class ValidationError(DocuMindError):
    """Raised when user input or uploaded files fail validation."""

    def __init__(self, message: str, *, code: str = "VALIDATION_ERROR") -> None:
        super().__init__(message, code=code, status_code=400)


class NotFoundError(DocuMindError):
    """Raised when a requested document or chat session does not exist."""

    def __init__(self, message: str, *, code: str = "NOT_FOUND") -> None:
        super().__init__(message, code=code, status_code=404)


class PDFExtractionError(DocuMindError):
    """Raised when a PDF is empty, corrupted, or unreadable."""

    def __init__(self, message: str, *, code: str = "PDF_EXTRACTION_ERROR") -> None:
        super().__init__(message, code=code, status_code=422)


class MissingAPIKeyError(DocuMindError):
    """Raised when an operation requires an LLM API key that is not configured."""

    def __init__(
        self,
        message: str = (
            "OpenAI API key is not configured. Please set OPENAI_API_KEY in backend/.env."
        ),
        *,
        code: str = "MISSING_API_KEY",
    ) -> None:
        super().__init__(message, code=code, status_code=503)


class LLMServiceError(DocuMindError):
    """Raised when the upstream LLM provider returns an error."""

    def __init__(self, message: str, *, code: str = "LLM_SERVICE_ERROR") -> None:
        super().__init__(message, code=code, status_code=502)


class VectorStoreError(DocuMindError):
    """Raised on FAISS indexing, persistence, or retrieval errors."""

    def __init__(self, message: str, *, code: str = "VECTOR_STORE_ERROR") -> None:
        super().__init__(message, code=code, status_code=500)


def register_exception_handlers(app: FastAPI) -> None:
    """Attach global exception handlers so API errors always follow a clean JSON schema."""

    @app.exception_handler(DocuMindError)
    async def handle_documind_error(_request: Request, exc: DocuMindError) -> JSONResponse:
        if exc.status_code >= 500:
            logger.error("%s (%s): %s", exc.code, exc.status_code, exc.message)
        else:
            logger.warning("%s (%s): %s", exc.code, exc.status_code, exc.message)
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message, "code": exc.code},
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled server exception: %s", type(exc).__name__)
        return JSONResponse(
            status_code=500,
            content={
                "detail": "An unexpected internal error occurred. Please check server logs.",
                "code": "INTERNAL_SERVER_ERROR",
            },
        )
