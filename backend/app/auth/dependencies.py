import logging
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status

from app.auth.jwt import SupabaseJWTVerifier
from app.auth.models import AuthenticatedUser
from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)


def get_token_verifier(settings: Annotated[Settings, Depends(get_settings)]) -> SupabaseJWTVerifier:
    try:
        return SupabaseJWTVerifier(settings)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication is not configured",
        ) from exc


async def require_authenticated_user(
    verifier: Annotated[SupabaseJWTVerifier, Depends(get_token_verifier)],
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
) -> AuthenticatedUser:
    if not authorization or not authorization.startswith("Bearer "):
        logger.info("authorization_failed", extra={"reason": "missing_bearer_token"})
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )

    token = authorization.removeprefix("Bearer ").strip()
    if not token:
        logger.info("authorization_failed", extra={"reason": "empty_bearer_token"})
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )

    return verifier.verify(token)
