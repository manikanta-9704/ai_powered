"""FastAPI application entrypoint for DocuMind."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import init_db
from app.routes import chat, documents, health
from app.utils.exceptions import register_exception_handlers
from app.utils.logging_config import setup_logging

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    setup_logging(settings.log_level)
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    settings.faiss_index_path.mkdir(parents=True, exist_ok=True)
    init_db()
    logger.info(
        "DocuMind backend initialized (model=%s, embedding=%s, llm_configured=%s)",
        settings.openai_model,
        settings.embedding_model,
        settings.is_openai_configured(),
    )
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="DocuMind – Intelligent Document Question Answering System",
        description=(
            "Production-style RAG backend powered by FastAPI, LangChain, "
            "HuggingFace Sentence Transformers, FAISS, SQLite, and OpenAI."
        ),
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    app.include_router(health.router, prefix="/api")
    app.include_router(documents.router, prefix="/api")
    app.include_router(chat.router, prefix="/api")

    return app


app = create_app()
