from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Response, status

from app.api.dependencies import get_identity_service
from app.auth.dependencies import require_authenticated_user
from app.auth.models import AuthenticatedUser
from app.schemas.identity import (
    OrganizationCreateRequest,
    OrganizationMemberAddRequest,
    OrganizationMemberResponse,
    OrganizationMemberUpdateRequest,
    OrganizationResponse,
    OrganizationUpdateRequest,
)
from app.services.identity import IdentityService

router = APIRouter(prefix="/organizations", tags=["organizations"])


@router.get("", response_model=list[OrganizationResponse])
async def list_organizations(
    actor: Annotated[AuthenticatedUser, Depends(require_authenticated_user)],
    identity: Annotated[IdentityService, Depends(get_identity_service)],
) -> list[OrganizationResponse]:
    return [
        OrganizationResponse.model_validate(item)
        for item in await identity.list_organizations(actor)
    ]


@router.post("", response_model=OrganizationResponse, status_code=status.HTTP_201_CREATED)
async def create_organization(
    payload: OrganizationCreateRequest,
    actor: Annotated[AuthenticatedUser, Depends(require_authenticated_user)],
    identity: Annotated[IdentityService, Depends(get_identity_service)],
) -> OrganizationResponse:
    return OrganizationResponse.model_validate(
        await identity.create_organization(
            actor=actor,
            name=payload.name,
            settings=payload.settings,
        )
    )


@router.get("/{organization_id}", response_model=OrganizationResponse)
async def get_organization(
    organization_id: UUID,
    actor: Annotated[AuthenticatedUser, Depends(require_authenticated_user)],
    identity: Annotated[IdentityService, Depends(get_identity_service)],
) -> OrganizationResponse:
    return OrganizationResponse.model_validate(
        await identity.get_organization(actor=actor, organization_id=organization_id)
    )


@router.patch("/{organization_id}", response_model=OrganizationResponse)
async def update_organization(
    organization_id: UUID,
    payload: OrganizationUpdateRequest,
    actor: Annotated[AuthenticatedUser, Depends(require_authenticated_user)],
    identity: Annotated[IdentityService, Depends(get_identity_service)],
) -> OrganizationResponse:
    return OrganizationResponse.model_validate(
        await identity.update_organization(
            actor=actor,
            organization_id=organization_id,
            name=payload.name,
            settings=payload.settings,
        )
    )


@router.get("/{organization_id}/members", response_model=list[OrganizationMemberResponse])
async def list_members(
    organization_id: UUID,
    actor: Annotated[AuthenticatedUser, Depends(require_authenticated_user)],
    identity: Annotated[IdentityService, Depends(get_identity_service)],
) -> list[OrganizationMemberResponse]:
    return [
        OrganizationMemberResponse.model_validate(item)
        for item in await identity.list_members(actor=actor, organization_id=organization_id)
    ]


@router.post(
    "/{organization_id}/members",
    response_model=OrganizationMemberResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_member(
    organization_id: UUID,
    payload: OrganizationMemberAddRequest,
    actor: Annotated[AuthenticatedUser, Depends(require_authenticated_user)],
    identity: Annotated[IdentityService, Depends(get_identity_service)],
) -> OrganizationMemberResponse:
    return OrganizationMemberResponse.model_validate(
        await identity.add_member(
            actor=actor,
            organization_id=organization_id,
            user_id=payload.user_id,
            role=payload.role,
        )
    )


@router.patch("/{organization_id}/members/{user_id}", response_model=OrganizationMemberResponse)
async def update_member(
    organization_id: UUID,
    user_id: UUID,
    payload: OrganizationMemberUpdateRequest,
    actor: Annotated[AuthenticatedUser, Depends(require_authenticated_user)],
    identity: Annotated[IdentityService, Depends(get_identity_service)],
) -> OrganizationMemberResponse:
    return OrganizationMemberResponse.model_validate(
        await identity.update_member(
            actor=actor,
            organization_id=organization_id,
            user_id=user_id,
            role=payload.role,
            member_status=payload.status,
        )
    )


@router.delete("/{organization_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_member(
    organization_id: UUID,
    user_id: UUID,
    actor: Annotated[AuthenticatedUser, Depends(require_authenticated_user)],
    identity: Annotated[IdentityService, Depends(get_identity_service)],
) -> Response:
    await identity.remove_member(
        actor=actor,
        organization_id=organization_id,
        user_id=user_id,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
