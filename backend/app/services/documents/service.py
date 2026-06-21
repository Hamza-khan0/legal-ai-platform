from datetime import UTC, datetime, timedelta
from typing import Protocol
from uuid import UUID

from fastapi import HTTPException, UploadFile, status
from httpx import HTTPError

from app.auth.models import AuthenticatedUser
from app.auth.permissions import OrganizationPermission, OrganizationRole, role_has_permission
from app.repositories.documents import DocumentRepository
from app.repositories.identity import Row
from app.repositories.workspace import WorkspaceRepository
from app.schemas.documents import DocumentListFilters, DocumentStatus, DocumentUpdateRequest, RetentionMode
from app.services.documents.malware import MalwareScanner
from app.services.documents.validation import validate_upload_file
from app.services.workspace import AuditContext


class ObjectStorage(Protocol):
    async def put_object(
        self,
        *,
        bucket: str,
        path: str,
        content: bytes,
        content_type: str,
    ) -> None:
        raise NotImplementedError

    async def delete_object(self, *, bucket: str, path: str) -> None:
        raise NotImplementedError

    async def create_signed_url(self, *, bucket: str, path: str, expires_in: int) -> str:
        raise NotImplementedError


class DocumentService:
    def __init__(
        self,
        *,
        repository: DocumentRepository,
        workspace_repository: WorkspaceRepository,
        storage: ObjectStorage,
        malware_scanner: MalwareScanner,
        storage_bucket: str,
        max_upload_size_mb: int,
        temporary_document_ttl_seconds: int,
    ) -> None:
        self._repository = repository
        self._workspace_repository = workspace_repository
        self._storage = storage
        self._malware_scanner = malware_scanner
        self._storage_bucket = storage_bucket
        self._max_upload_size_bytes = max_upload_size_mb * 1024 * 1024
        self._temporary_document_ttl_seconds = temporary_document_ttl_seconds

    async def upload_document(
        self,
        *,
        actor: AuthenticatedUser,
        matter_id: UUID,
        upload: UploadFile,
        retention_mode: RetentionMode,
        audit: AuditContext,
    ) -> Row:
        matter = await self._require_matter_permission(
            actor=actor,
            matter_id=matter_id,
            permission=OrganizationPermission.upload_document,
            audit=audit,
        )
        expires_at = self._expiry_for_retention(retention_mode)
        document = await self._repository.create_pending_document(
            matter_id=matter_id,
            organization_id=matter["organization_id"],
            uploaded_by=actor.id,
            storage_bucket=self._storage_bucket,
            retention_mode=retention_mode.value,
            expires_at=expires_at,
            metadata={"malware_scan_status": "not_started"},
        )
        await self._audit(
            actor=actor,
            action="document.upload_started",
            document=document,
            audit=audit,
            metadata={"retention_mode": retention_mode.value},
        )

        storage_path: str | None = None
        try:
            validated = await validate_upload_file(
                upload=upload,
                max_size_bytes=self._max_upload_size_bytes,
            )
            scan = await self._malware_scanner.scan(
                filename=validated.stored_filename,
                content=validated.content,
            )
            storage_path = self._storage_path(
                organization_id=matter["organization_id"],
                matter_id=matter_id,
                document_id=document["id"],
                stored_filename=validated.stored_filename,
            )
            metadata = {
                "malware_scan_status": scan.status,
                "malware_scan_detail": scan.detail,
            }
            document = await self._repository.mark_uploading(
                document_id=document["id"],
                original_filename=validated.original_filename,
                stored_filename=validated.stored_filename,
                storage_path=storage_path,
                mime_type=validated.mime_type,
                file_extension=validated.file_extension,
                size_bytes=validated.size_bytes,
                checksum_sha256=validated.checksum_sha256,
                metadata=metadata,
            )
            await self._storage.put_object(
                bucket=self._storage_bucket,
                path=storage_path,
                content=validated.content,
                content_type=validated.mime_type,
            )
            document = await self._repository.mark_available(
                document_id=document["id"],
                metadata=metadata,
            )
        except HTTPException as exc:
            await self._repository.mark_failed(
                document_id=document["id"],
                metadata={"failure_reason": exc.detail, "malware_scan_status": "not_run"},
            )
            await self._audit(
                actor=actor,
                action="document.rejected",
                document=document,
                audit=audit,
                metadata={"reason": str(exc.detail)},
            )
            raise
        except (HTTPError, OSError) as exc:
            if storage_path:
                await self._storage.delete_object(bucket=self._storage_bucket, path=storage_path)
            document = await self._repository.mark_failed(
                document_id=document["id"],
                metadata={"failure_reason": "storage_upload_failed"},
            )
            await self._audit(
                actor=actor,
                action="document.upload_failed",
                document=document,
                audit=audit,
                metadata={"reason": "storage_upload_failed"},
            )
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Document storage upload failed",
            ) from exc

        await self._audit(
            actor=actor,
            action="document.upload_completed",
            document=document,
            audit=audit,
            metadata={"size_bytes": document["size_bytes"]},
        )
        return document

    async def list_documents(
        self,
        *,
        actor: AuthenticatedUser,
        matter_id: UUID,
        filters: DocumentListFilters,
    ) -> list[Row]:
        await self._require_matter_permission(
            actor=actor,
            matter_id=matter_id,
            permission=OrganizationPermission.read_document,
        )
        return await self._repository.list_documents(
            matter_id=matter_id,
            limit=filters.limit,
            offset=filters.offset,
            status=filters.status,
        )

    async def get_document(
        self,
        *,
        actor: AuthenticatedUser,
        document_id: UUID,
        audit: AuditContext | None = None,
    ) -> Row:
        document = await self._require_document_permission(
            actor=actor,
            document_id=document_id,
            permission=OrganizationPermission.read_document,
            audit=audit,
        )
        if audit:
            await self._audit(
                actor=actor,
                action="document.viewed",
                document=document,
                audit=audit,
                metadata={},
            )
        return document

    async def create_download_url(
        self,
        *,
        actor: AuthenticatedUser,
        document_id: UUID,
        audit: AuditContext,
        expires_in: int = 300,
    ) -> Row:
        document = await self._require_document_permission(
            actor=actor,
            document_id=document_id,
            permission=OrganizationPermission.download_document,
            audit=audit,
        )
        if document["status"] != DocumentStatus.available.value:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Document is not available for download",
            )
        signed_url = await self._storage.create_signed_url(
            bucket=document["storage_bucket"],
            path=document["storage_path"],
            expires_in=expires_in,
        )
        await self._audit(
            actor=actor,
            action="document.signed_download_generated",
            document=document,
            audit=audit,
            metadata={"expires_in_seconds": expires_in},
        )
        return {"document_id": document_id, "download_url": signed_url, "expires_in_seconds": expires_in}

    async def update_document(
        self,
        *,
        actor: AuthenticatedUser,
        document_id: UUID,
        payload: DocumentUpdateRequest,
        audit: AuditContext,
    ) -> Row:
        document = await self._require_document_permission(
            actor=actor,
            document_id=document_id,
            permission=OrganizationPermission.manage_document,
            audit=audit,
        )
        expires_at = None
        if payload.retention_mode == RetentionMode.temporary:
            expires_at = self._expiry_for_retention(RetentionMode.temporary)
        updated = await self._repository.update_document(
            document_id=document_id,
            retention_mode=payload.retention_mode.value if payload.retention_mode else None,
            expires_at=expires_at,
            metadata=payload.metadata,
        )
        action = "document.retention_changed" if payload.retention_mode else "document.metadata_updated"
        await self._audit(
            actor=actor,
            action=action,
            document=updated,
            audit=audit,
            metadata={},
        )
        return updated

    async def delete_document(
        self,
        *,
        actor: AuthenticatedUser,
        document_id: UUID,
        permanent: bool,
        audit: AuditContext,
    ) -> None:
        permission = (
            OrganizationPermission.permanently_delete_document
            if permanent
            else OrganizationPermission.manage_document
        )
        document = await self._require_document_permission(
            actor=actor,
            document_id=document_id,
            permission=permission,
            audit=audit,
        )
        if permanent:
            await self._storage.delete_object(
                bucket=document["storage_bucket"],
                path=document["storage_path"],
            )
            await self._repository.permanently_delete_document(document_id=document_id)
            await self._audit(
                actor=actor,
                action="document.permanently_deleted",
                document=document,
                audit=audit,
                metadata={},
            )
            return

        deleted = await self._repository.soft_delete_document(document_id=document_id)
        await self._audit(
            actor=actor,
            action="document.soft_deleted",
            document=deleted,
            audit=audit,
            metadata={},
        )

    async def cleanup_documents(self, *, limit: int = 100) -> list[Row]:
        cleaned: list[Row] = []
        for document in await self._repository.list_cleanup_candidates(limit=limit):
            if document["storage_path"]:
                await self._storage.delete_object(
                    bucket=document["storage_bucket"],
                    path=document["storage_path"],
                )
            cleaned.append(await self._repository.soft_delete_document(document_id=document["id"]))
        return cleaned

    async def _require_matter_permission(
        self,
        *,
        actor: AuthenticatedUser,
        matter_id: UUID,
        permission: OrganizationPermission,
        audit: AuditContext | None = None,
    ) -> Row:
        matter = await self._workspace_repository.get_matter_for_user(
            matter_id=matter_id,
            user_id=actor.id,
        )
        if not matter:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Matter not found")
        role = OrganizationRole(matter["current_user_role"])
        if not role_has_permission(role, permission):
            if audit:
                await self._audit_raw(
                    actor=actor,
                    action="document.unauthorized_access",
                    organization_id=matter["organization_id"],
                    matter_id=matter_id,
                    resource_id=matter_id,
                    resource_type="matter",
                    audit=audit,
                    metadata={"permission": permission.value},
                )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return matter

    async def _require_document_permission(
        self,
        *,
        actor: AuthenticatedUser,
        document_id: UUID,
        permission: OrganizationPermission,
        audit: AuditContext | None,
    ) -> Row:
        document = await self._repository.get_document_for_user(
            document_id=document_id,
            user_id=actor.id,
        )
        if not document:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
        role = OrganizationRole(document["current_user_role"])
        if not role_has_permission(role, permission):
            if audit:
                await self._audit(
                    actor=actor,
                    action="document.unauthorized_access",
                    document=document,
                    audit=audit,
                    metadata={"permission": permission.value},
                )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        if document["status"] in {DocumentStatus.deleted.value, DocumentStatus.expired.value}:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
        return document

    def _expiry_for_retention(self, retention_mode: RetentionMode) -> datetime | None:
        if retention_mode != RetentionMode.temporary:
            return None
        return datetime.now(tz=UTC) + timedelta(seconds=self._temporary_document_ttl_seconds)

    def _storage_path(
        self,
        *,
        organization_id: UUID,
        matter_id: UUID,
        document_id: UUID,
        stored_filename: str,
    ) -> str:
        return (
            f"organizations/{organization_id}/matters/{matter_id}/"
            f"documents/{document_id}/{stored_filename}"
        )

    async def _audit(
        self,
        *,
        actor: AuthenticatedUser,
        action: str,
        document: Row,
        audit: AuditContext,
        metadata: dict[str, object],
    ) -> None:
        await self._audit_raw(
            actor=actor,
            action=action,
            organization_id=document["organization_id"],
            matter_id=document["matter_id"],
            resource_id=document["id"],
            resource_type="document",
            audit=audit,
            metadata=metadata,
        )

    async def _audit_raw(
        self,
        *,
        actor: AuthenticatedUser,
        action: str,
        organization_id: UUID | None,
        matter_id: UUID | None,
        resource_id: UUID | None,
        resource_type: str,
        audit: AuditContext,
        metadata: dict[str, object],
    ) -> None:
        await self._workspace_repository.create_audit_event(
            organization_id=organization_id,
            actor_user_id=actor.id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            matter_id=matter_id,
            request_id=audit.request_id,
            ip_address=audit.ip_address,
            user_agent=audit.user_agent,
            metadata=metadata,
        )
