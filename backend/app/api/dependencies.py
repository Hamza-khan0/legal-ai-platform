from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.db.session import get_db_session
from app.repositories.documents import DocumentRepository, SQLAlchemyDocumentRepository
from app.repositories.identity import IdentityRepository, SQLAlchemyIdentityRepository
from app.repositories.workspace import SQLAlchemyWorkspaceRepository, WorkspaceRepository
from app.services.documents.malware import DevelopmentMalwareScanner, MalwareScanner
from app.services.documents.service import DocumentService
from app.services.identity import IdentityService
from app.services.storage.supabase_storage import (
    SupabaseObjectStorage,
    SupabaseStorageSettings,
)
from app.services.workspace import WorkspaceService


async def get_identity_repository(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> AsyncIterator[IdentityRepository]:
    yield SQLAlchemyIdentityRepository(session)


async def get_identity_service(
    repository: Annotated[IdentityRepository, Depends(get_identity_repository)],
) -> IdentityService:
    return IdentityService(repository)


async def get_workspace_repository(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> AsyncIterator[WorkspaceRepository]:
    yield SQLAlchemyWorkspaceRepository(session)


async def get_workspace_service(
    workspace_repository: Annotated[WorkspaceRepository, Depends(get_workspace_repository)],
    identity_service: Annotated[IdentityService, Depends(get_identity_service)],
) -> WorkspaceService:
    return WorkspaceService(repository=workspace_repository, identity=identity_service)


async def get_document_repository(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> AsyncIterator[DocumentRepository]:
    yield SQLAlchemyDocumentRepository(session)


async def get_malware_scanner() -> MalwareScanner:
    return DevelopmentMalwareScanner()


async def get_object_storage(
    settings: Annotated[Settings, Depends(get_settings)],
) -> SupabaseObjectStorage:
    if not settings.supabase_url or not settings.supabase_service_role_key:
        from fastapi import HTTPException, status

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Supabase Storage is not configured",
        )
    return SupabaseObjectStorage(
        SupabaseStorageSettings(
            supabase_url=settings.supabase_url,
            service_role_key=settings.supabase_service_role_key,
        )
    )


async def get_document_service(
    document_repository: Annotated[DocumentRepository, Depends(get_document_repository)],
    workspace_repository: Annotated[WorkspaceRepository, Depends(get_workspace_repository)],
    storage: Annotated[SupabaseObjectStorage, Depends(get_object_storage)],
    malware_scanner: Annotated[MalwareScanner, Depends(get_malware_scanner)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> DocumentService:
    return DocumentService(
        repository=document_repository,
        workspace_repository=workspace_repository,
        storage=storage,
        malware_scanner=malware_scanner,
        storage_bucket=settings.supabase_storage_bucket,
        max_upload_size_mb=settings.max_upload_size_mb,
        temporary_document_ttl_seconds=settings.temporary_document_ttl_seconds,
    )
