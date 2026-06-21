from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, Query, Request, Response, UploadFile, status

from app.api.dependencies import get_document_service
from app.api.v1.endpoints.matters import audit_context
from app.auth.dependencies import require_authenticated_user
from app.auth.models import AuthenticatedUser
from app.schemas.documents import (
    DocumentDownloadResponse,
    DocumentListFilters,
    DocumentResponse,
    DocumentStatus,
    DocumentUpdateRequest,
    RetentionMode,
)
from app.services.documents.service import DocumentService

router = APIRouter(tags=["documents"])


@router.post(
    "/matters/{matter_id}/documents",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(
    matter_id: UUID,
    request: Request,
    actor: Annotated[AuthenticatedUser, Depends(require_authenticated_user)],
    documents: Annotated[DocumentService, Depends(get_document_service)],
    file: Annotated[UploadFile, File()],
    retention_mode: RetentionMode = RetentionMode.matter,
) -> DocumentResponse:
    return DocumentResponse.model_validate(
        await documents.upload_document(
            actor=actor,
            matter_id=matter_id,
            upload=file,
            retention_mode=retention_mode,
            audit=audit_context(request),
        )
    )


@router.get("/matters/{matter_id}/documents", response_model=list[DocumentResponse])
async def list_documents(
    matter_id: UUID,
    actor: Annotated[AuthenticatedUser, Depends(require_authenticated_user)],
    documents: Annotated[DocumentService, Depends(get_document_service)],
    status_filter: Annotated[DocumentStatus | None, Query(alias="status")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[DocumentResponse]:
    filters = DocumentListFilters(limit=limit, offset=offset, status=status_filter)
    return [
        DocumentResponse.model_validate(item)
        for item in await documents.list_documents(
            actor=actor,
            matter_id=matter_id,
            filters=filters,
        )
    ]


@router.get("/documents/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: UUID,
    request: Request,
    actor: Annotated[AuthenticatedUser, Depends(require_authenticated_user)],
    documents: Annotated[DocumentService, Depends(get_document_service)],
) -> DocumentResponse:
    return DocumentResponse.model_validate(
        await documents.get_document(
            actor=actor,
            document_id=document_id,
            audit=audit_context(request),
        )
    )


@router.get("/documents/{document_id}/download", response_model=DocumentDownloadResponse)
async def download_document(
    document_id: UUID,
    request: Request,
    actor: Annotated[AuthenticatedUser, Depends(require_authenticated_user)],
    documents: Annotated[DocumentService, Depends(get_document_service)],
) -> DocumentDownloadResponse:
    return DocumentDownloadResponse.model_validate(
        await documents.create_download_url(
            actor=actor,
            document_id=document_id,
            audit=audit_context(request),
        )
    )


@router.patch("/documents/{document_id}", response_model=DocumentResponse)
async def update_document(
    document_id: UUID,
    payload: DocumentUpdateRequest,
    request: Request,
    actor: Annotated[AuthenticatedUser, Depends(require_authenticated_user)],
    documents: Annotated[DocumentService, Depends(get_document_service)],
) -> DocumentResponse:
    return DocumentResponse.model_validate(
        await documents.update_document(
            actor=actor,
            document_id=document_id,
            payload=payload,
            audit=audit_context(request),
        )
    )


@router.delete("/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: UUID,
    request: Request,
    actor: Annotated[AuthenticatedUser, Depends(require_authenticated_user)],
    documents: Annotated[DocumentService, Depends(get_document_service)],
    permanent: bool = False,
) -> Response:
    await documents.delete_document(
        actor=actor,
        document_id=document_id,
        permanent=permanent,
        audit=audit_context(request),
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
