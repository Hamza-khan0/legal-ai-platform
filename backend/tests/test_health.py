import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings


def test_root_health(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "legal-ai-backend",
        "version": "0.1.0",
    }


def test_health_endpoint(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_readiness_does_not_expose_credentials(client: TestClient) -> None:
    response = client.get("/api/v1/health/ready")
    assert response.status_code == 200
    payload = response.json()
    assert payload["service"] == "legal-ai-backend"
    assert "integrations" in payload
    assert payload["integrations"]["openai"]["status"] == "not_configured"
    assert "api_key" not in str(payload).lower()


def test_frontend_url_rejects_wildcard_for_credentialed_cors() -> None:
    with pytest.raises(ValueError, match="cannot contain"):
        Settings(frontend_url="*")


def test_production_requires_debug_disabled() -> None:
    with pytest.raises(ValueError, match="DEBUG must be false"):
        Settings(app_env="production", debug=True)


def test_multiple_frontend_origins_are_parsed() -> None:
    settings = Settings(frontend_url="http://localhost:3000, https://example.com")
    assert settings.cors_origins == ["http://localhost:3000", "https://example.com"]
