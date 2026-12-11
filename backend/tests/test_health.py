"""Tests for the API health route."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_endpoint_returns_ok() -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["app"] == "NEXUS AI"
    assert body["environment"] == "development"


def test_root_endpoint_returns_service_status() -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["health"] == "/api/health"
