"""Tests for system health and settings endpoints."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.config import Settings


def test_health_endpoint_reports_ready_state(api_client: TestClient) -> None:
    response = api_client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["database"] == "ok"
    assert data["vector_store_ready"] is True
    assert data["indexed_documents"] == 0
    assert data["llm_configured"] is True


def test_settings_endpoint_never_exposes_api_key(
    api_client: TestClient, test_settings: Settings
) -> None:
    response = api_client.get("/api/settings")
    assert response.status_code == 200
    body_text = response.text
    assert test_settings.openai_api_key not in body_text
    data = response.json()
    assert data["chunk_size_presets"] == [500, 800, 1000]
    assert data["chunk_overlap_presets"] == [100, 150, 200]
    assert data["default_top_k"] == 4
