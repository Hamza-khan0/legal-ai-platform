from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.dependencies import get_identity_service
from app.auth.dependencies import require_authenticated_user
from app.auth.models import AuthenticatedUser
from app.schemas.identity import AuthMeResponse
from app.services.identity import IdentityService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/me", response_model=AuthMeResponse)
async def get_me(
    actor: Annotated[AuthenticatedUser, Depends(require_authenticated_user)],
    identity: Annotated[IdentityService, Depends(get_identity_service)],
) -> AuthMeResponse:
    return AuthMeResponse.model_validate(await identity.get_current_user(actor))
