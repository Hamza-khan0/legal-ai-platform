from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request

from app.api.dependencies import get_workspace_service
from app.api.v1.endpoints.matters import audit_context
from app.auth.dependencies import require_authenticated_user
from app.auth.models import AuthenticatedUser
from app.schemas.workspace import AuditEventResponse
from app.services.workspace import WorkspaceService

router = APIRouter(tags=["audit-events"])


@router.get(
    "/organizations/{organization_id}/audit-events",
    response_model=list[AuditEventResponse],
)
async def list_organization_audit_events(
    organization_id: UUID,
    request: Request,
    actor: Annotated[AuthenticatedUser, Depends(require_authenticated_user)],
    workspace: Annotated[WorkspaceService, Depends(get_workspace_service)],
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[AuditEventResponse]:
    return [
        AuditEventResponse.model_validate(item)
        for item in await workspace.list_organization_audit_events(
            actor=actor,
            organization_id=organization_id,
            limit=limit,
            offset=offset,
            audit=audit_context(request),
        )
    ]
