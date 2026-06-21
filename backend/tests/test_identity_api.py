from uuid import UUID

from fastapi import HTTPException, status
from fastapi.testclient import TestClient

from app.api.dependencies import get_identity_service
from app.auth.dependencies import get_token_verifier, require_authenticated_user
from app.auth.models import AuthenticatedUser
from app.main import app
from app.services.identity import IdentityService
from tests.fakes import FakeIdentityRepository

USER_ID = UUID("00000000-0000-0000-0000-000000000101")


def override_user() -> AuthenticatedUser:
    return AuthenticatedUser(id=USER_ID, email="owner@example.com")


def test_unauthenticated_profile_request_is_rejected(client: TestClient) -> None:
    response = client.get("/api/v1/profile")
    assert response.status_code in {401, 503}


def test_invalid_access_token_is_rejected(client: TestClient) -> None:
    class RejectingVerifier:
        def verify(self, token: str) -> AuthenticatedUser:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired access token",
            )

    app.dependency_overrides[get_token_verifier] = lambda: RejectingVerifier()
    try:
        response = client.get("/api/v1/profile", headers={"Authorization": "Bearer invalid"})
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or expired access token"


def test_authenticated_user_can_create_and_list_organization(client: TestClient) -> None:
    repository = FakeIdentityRepository()
    repository.add_profile(USER_ID, "owner@example.com")
    service = IdentityService(repository)

    app.dependency_overrides[require_authenticated_user] = override_user
    app.dependency_overrides[get_identity_service] = lambda: service
    try:
        create_response = client.post("/api/v1/organizations", json={"name": "Firm"})
        list_response = client.get("/api/v1/organizations")
    finally:
        app.dependency_overrides.clear()

    assert create_response.status_code == 201
    assert create_response.json()["current_user_role"] == "owner"
    assert list_response.status_code == 200
    assert len(list_response.json()) == 1
