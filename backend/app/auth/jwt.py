from uuid import UUID

import jwt
from fastapi import HTTPException, status
from jwt import PyJWKClient

from app.auth.models import AuthenticatedUser
from app.core.config import Settings


class SupabaseJWTVerifier:
    def __init__(self, settings: Settings) -> None:
        if not settings.supabase_url or not settings.supabase_jwks_url:
            raise ValueError("SUPABASE_URL is required for backend token validation")
        self._issuer = settings.supabase_auth_issuer
        self._audience = settings.supabase_jwt_audience
        self._jwks_client = PyJWKClient(settings.supabase_jwks_url)

    def verify(self, token: str) -> AuthenticatedUser:
        try:
            signing_key = self._jwks_client.get_signing_key_from_jwt(token)
            payload = jwt.decode(
                token,
                signing_key.key,
                algorithms=["RS256", "ES256"],
                audience=self._audience,
                issuer=self._issuer,
            )
        except jwt.PyJWTError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired access token",
            ) from exc

        subject = payload.get("sub")
        if not subject:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid access token subject",
            )

        try:
            user_id = UUID(subject)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid access token subject",
            ) from exc

        return AuthenticatedUser(
            id=user_id,
            email=payload.get("email"),
            access_token_id=payload.get("jti"),
        )
