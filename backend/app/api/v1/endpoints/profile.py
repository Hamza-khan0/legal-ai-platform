from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.dependencies import get_identity_service
from app.auth.dependencies import require_authenticated_user
from app.auth.models import AuthenticatedUser
from app.schemas.identity import ProfileResponse, ProfileUpdateRequest
from app.services.identity import IdentityService

router = APIRouter(prefix="/profile", tags=["profile"])


@router.get("", response_model=ProfileResponse)
async def get_profile(
    actor: Annotated[AuthenticatedUser, Depends(require_authenticated_user)],
    identity: Annotated[IdentityService, Depends(get_identity_service)],
) -> ProfileResponse:
    return ProfileResponse.model_validate(await identity.get_profile(actor))


@router.patch("", response_model=ProfileResponse)
async def update_profile(
    payload: ProfileUpdateRequest,
    actor: Annotated[AuthenticatedUser, Depends(require_authenticated_user)],
    identity: Annotated[IdentityService, Depends(get_identity_service)],
) -> ProfileResponse:
    return ProfileResponse.model_validate(
        await identity.update_profile(
            actor=actor,
            full_name=payload.full_name,
            avatar_url=payload.avatar_url,
        )
    )
