from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response, status

from app.api.dependencies import get_workspace_service
from app.auth.dependencies import require_authenticated_user
from app.auth.models import AuthenticatedUser
from app.schemas.workspace import (
    AuditEventResponse,
    ConversationCreateRequest,
    ConversationResponse,
    MatterCreateRequest,
    MatterFilters,
    MatterResponse,
    MatterSort,
    MatterStatus,
    MatterUpdateRequest,
    PageParams,
)
from app.services.workspace import AuditContext, WorkspaceService

router = APIRouter(tags=["matters"])


def audit_context(request: Request) -> AuditContext:
    return AuditContext(
        request_id=getattr(request.state, "request_id", None),
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )


@router.get("/matters", response_model=list[MatterResponse])
async def list_matters(
    actor: Annotated[AuthenticatedUser, Depends(require_authenticated_user)],
    workspace: Annotated[WorkspaceService, Depends(get_workspace_service)],
    status_filter: Annotated[MatterStatus | None, Query(alias="status")] = None,
    jurisdiction_code: Annotated[str | None, Query(max_length=20)] = None,
    matter_type: Annotated[str | None, Query(max_length=100)] = None,
    created_by: UUID | None = None,
    search: Annotated[str | None, Query(max_length=200)] = None,
    sort: MatterSort = MatterSort.updated_at,
    direction: Annotated[str, Query(pattern="^(asc|desc)$")] = "desc",
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[MatterResponse]:
    filters = MatterFilters(
        status=status_filter,
        jurisdiction_code=jurisdiction_code,
        matter_type=matter_type,
        created_by=created_by,
        search=search,
        sort_by=sort,
        direction=direction,
        limit=limit,
        offset=offset,
    )
    return [
        MatterResponse.model_validate(item)
        for item in await workspace.list_matters(actor=actor, filters=filters)
    ]


@router.post("/matters", response_model=MatterResponse, status_code=status.HTTP_201_CREATED)
async def create_matter(
    payload: MatterCreateRequest,
    request: Request,
    actor: Annotated[AuthenticatedUser, Depends(require_authenticated_user)],
    workspace: Annotated[WorkspaceService, Depends(get_workspace_service)],
) -> MatterResponse:
    return MatterResponse.model_validate(
        await workspace.create_matter(
            actor=actor,
            payload=payload,
            audit=audit_context(request),
        )
    )


@router.get("/matters/{matter_id}", response_model=MatterResponse)
async def get_matter(
    matter_id: UUID,
    actor: Annotated[AuthenticatedUser, Depends(require_authenticated_user)],
    workspace: Annotated[WorkspaceService, Depends(get_workspace_service)],
) -> MatterResponse:
    return MatterResponse.model_validate(
        await workspace.get_matter(actor=actor, matter_id=matter_id)
    )


@router.patch("/matters/{matter_id}", response_model=MatterResponse)
async def update_matter(
    matter_id: UUID,
    payload: MatterUpdateRequest,
    request: Request,
    actor: Annotated[AuthenticatedUser, Depends(require_authenticated_user)],
    workspace: Annotated[WorkspaceService, Depends(get_workspace_service)],
) -> MatterResponse:
    return MatterResponse.model_validate(
        await workspace.update_matter(
            actor=actor,
            matter_id=matter_id,
            payload=payload,
            audit=audit_context(request),
        )
    )


@router.delete("/matters/{matter_id}", status_code=status.HTTP_204_NO_CONTENT)
async def archive_matter(
    matter_id: UUID,
    request: Request,
    actor: Annotated[AuthenticatedUser, Depends(require_authenticated_user)],
    workspace: Annotated[WorkspaceService, Depends(get_workspace_service)],
) -> Response:
    await workspace.archive_matter(actor=actor, matter_id=matter_id, audit=audit_context(request))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/matters/{matter_id}/conversations",
    response_model=ConversationResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_conversation(
    matter_id: UUID,
    payload: ConversationCreateRequest,
    request: Request,
    actor: Annotated[AuthenticatedUser, Depends(require_authenticated_user)],
    workspace: Annotated[WorkspaceService, Depends(get_workspace_service)],
) -> ConversationResponse:
    return ConversationResponse.model_validate(
        await workspace.create_conversation(
            actor=actor,
            matter_id=matter_id,
            payload=payload,
            audit=audit_context(request),
        )
    )


@router.get("/matters/{matter_id}/conversations", response_model=list[ConversationResponse])
async def list_conversations(
    matter_id: UUID,
    actor: Annotated[AuthenticatedUser, Depends(require_authenticated_user)],
    workspace: Annotated[WorkspaceService, Depends(get_workspace_service)],
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[ConversationResponse]:
    page = PageParams(limit=limit, offset=offset)
    return [
        ConversationResponse.model_validate(item)
        for item in await workspace.list_conversations(
            actor=actor,
            matter_id=matter_id,
            limit=page.limit,
            offset=page.offset,
        )
    ]


@router.get("/matters/{matter_id}/audit-events", response_model=list[AuditEventResponse])
async def list_matter_audit_events(
    matter_id: UUID,
    request: Request,
    actor: Annotated[AuthenticatedUser, Depends(require_authenticated_user)],
    workspace: Annotated[WorkspaceService, Depends(get_workspace_service)],
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[AuditEventResponse]:
    return [
        AuditEventResponse.model_validate(item)
        for item in await workspace.list_matter_audit_events(
            actor=actor,
            matter_id=matter_id,
            limit=limit,
            offset=offset,
            audit=audit_context(request),
        )
    ]
