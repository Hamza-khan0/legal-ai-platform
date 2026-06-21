from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response, status

from app.api.dependencies import get_workspace_service
from app.api.v1.endpoints.matters import audit_context
from app.auth.dependencies import require_authenticated_user
from app.auth.models import AuthenticatedUser
from app.schemas.workspace import (
    ConversationResponse,
    ConversationUpdateRequest,
    MessageCreateRequest,
    MessageResponse,
)
from app.services.workspace import WorkspaceService

router = APIRouter(tags=["conversations"])


@router.get("/conversations/{conversation_id}", response_model=ConversationResponse)
async def get_conversation(
    conversation_id: UUID,
    actor: Annotated[AuthenticatedUser, Depends(require_authenticated_user)],
    workspace: Annotated[WorkspaceService, Depends(get_workspace_service)],
) -> ConversationResponse:
    return ConversationResponse.model_validate(
        await workspace.get_conversation(actor=actor, conversation_id=conversation_id)
    )


@router.patch("/conversations/{conversation_id}", response_model=ConversationResponse)
async def update_conversation(
    conversation_id: UUID,
    payload: ConversationUpdateRequest,
    request: Request,
    actor: Annotated[AuthenticatedUser, Depends(require_authenticated_user)],
    workspace: Annotated[WorkspaceService, Depends(get_workspace_service)],
) -> ConversationResponse:
    return ConversationResponse.model_validate(
        await workspace.update_conversation(
            actor=actor,
            conversation_id=conversation_id,
            payload=payload,
            audit=audit_context(request),
        )
    )


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def archive_conversation(
    conversation_id: UUID,
    request: Request,
    actor: Annotated[AuthenticatedUser, Depends(require_authenticated_user)],
    workspace: Annotated[WorkspaceService, Depends(get_workspace_service)],
) -> Response:
    await workspace.archive_conversation(
        actor=actor,
        conversation_id=conversation_id,
        audit=audit_context(request),
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/conversations/{conversation_id}/messages",
    response_model=MessageResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_message(
    conversation_id: UUID,
    payload: MessageCreateRequest,
    request: Request,
    actor: Annotated[AuthenticatedUser, Depends(require_authenticated_user)],
    workspace: Annotated[WorkspaceService, Depends(get_workspace_service)],
) -> MessageResponse:
    return MessageResponse.model_validate(
        await workspace.create_user_message(
            actor=actor,
            conversation_id=conversation_id,
            payload=payload,
            audit=audit_context(request),
        )
    )


@router.get("/conversations/{conversation_id}/messages", response_model=list[MessageResponse])
async def list_messages(
    conversation_id: UUID,
    actor: Annotated[AuthenticatedUser, Depends(require_authenticated_user)],
    workspace: Annotated[WorkspaceService, Depends(get_workspace_service)],
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[MessageResponse]:
    return [
        MessageResponse.model_validate(item)
        for item in await workspace.list_messages(
            actor=actor,
            conversation_id=conversation_id,
            limit=limit,
            offset=offset,
        )
    ]
