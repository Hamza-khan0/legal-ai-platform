from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from app.api.dependencies import get_workspace_service
from app.auth.dependencies import require_authenticated_user
from app.auth.models import AuthenticatedUser
from app.schemas.workspace import MessageResponse
from app.services.workspace import WorkspaceService

router = APIRouter(prefix="/messages", tags=["messages"])


@router.get("/{message_id}", response_model=MessageResponse)
async def get_message(
    message_id: UUID,
    actor: Annotated[AuthenticatedUser, Depends(require_authenticated_user)],
    workspace: Annotated[WorkspaceService, Depends(get_workspace_service)],
) -> MessageResponse:
    return MessageResponse.model_validate(
        await workspace.get_message(actor=actor, message_id=message_id)
    )
