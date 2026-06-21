from collections.abc import Sequence
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.identity import Row
from app.schemas.documents import DocumentStatus


def _row(mapping: Any) -> Row:
    return dict(mapping)


def _rows(mappings: Sequence[Any]) -> list[Row]:
    return [dict(item) for item in mappings]


class DocumentRepository:
    async def create_pending_document(
        self,
        *,
        matter_id: UUID,
        organization_id: UUID,
        uploaded_by: UUID,
        storage_bucket: str,
        retention_mode: str,
        expires_at: datetime | None,
        metadata: dict[str, object],
    ) -> Row:
        raise NotImplementedError

    async def mark_uploading(
        self,
        *,
        document_id: UUID,
        original_filename: str,
        stored_filename: str,
        storage_path: str,
        mime_type: str,
        file_extension: str,
        size_bytes: int,
        checksum_sha256: str,
        metadata: dict[str, object],
    ) -> Row:
        raise NotImplementedError

    async def mark_available(self, *, document_id: UUID, metadata: dict[str, object]) -> Row:
        raise NotImplementedError

    async def mark_failed(self, *, document_id: UUID, metadata: dict[str, object]) -> Row:
        raise NotImplementedError

    async def list_documents(
        self,
        *,
        matter_id: UUID,
        limit: int,
        offset: int,
        status: DocumentStatus | None,
    ) -> list[Row]:
        raise NotImplementedError

    async def get_document_for_user(self, *, document_id: UUID, user_id: UUID) -> Row | None:
        raise NotImplementedError

    async def update_document(
        self,
        *,
        document_id: UUID,
        retention_mode: str | None,
        expires_at: datetime | None,
        metadata: dict[str, object] | None,
    ) -> Row:
        raise NotImplementedError

    async def soft_delete_document(self, *, document_id: UUID) -> Row:
        raise NotImplementedError

    async def permanently_delete_document(self, *, document_id: UUID) -> None:
        raise NotImplementedError

    async def list_cleanup_candidates(self, *, limit: int) -> list[Row]:
        raise NotImplementedError


DOCUMENT_COLUMNS = """
id, organization_id, matter_id, uploaded_by, original_filename, stored_filename,
storage_bucket, storage_path, mime_type, file_extension, size_bytes, checksum_sha256,
status, retention_mode, expires_at, uploaded_at, deleted_at, created_at, updated_at, metadata
"""


class SQLAlchemyDocumentRepository(DocumentRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create_pending_document(
        self,
        *,
        matter_id: UUID,
        organization_id: UUID,
        uploaded_by: UUID,
        storage_bucket: str,
        retention_mode: str,
        expires_at: datetime | None,
        metadata: dict[str, object],
    ) -> Row:
        result = await self._session.execute(
            text(
                f"""
                insert into public.uploaded_documents (
                    organization_id, matter_id, uploaded_by, storage_bucket, storage_key,
                    original_filename, stored_filename, storage_path, content_type, mime_type,
                    file_extension, size_bytes, status, retention_mode, expires_at, created_by,
                    metadata
                )
                values (
                    :organization_id, :matter_id, :uploaded_by, :storage_bucket, '',
                    'pending', 'pending', null, 'application/octet-stream',
                    'application/octet-stream', '', 0, 'pending', :retention_mode,
                    :expires_at, :uploaded_by, cast(:metadata as jsonb)
                )
                returning {DOCUMENT_COLUMNS}
                """
            ),
            {
                "matter_id": matter_id,
                "organization_id": organization_id,
                "uploaded_by": uploaded_by,
                "storage_bucket": storage_bucket,
                "retention_mode": retention_mode,
                "expires_at": expires_at,
                "metadata": metadata,
            },
        )
        await self._session.commit()
        return _row(result.mappings().one())

    async def mark_uploading(
        self,
        *,
        document_id: UUID,
        original_filename: str,
        stored_filename: str,
        storage_path: str,
        mime_type: str,
        file_extension: str,
        size_bytes: int,
        checksum_sha256: str,
        metadata: dict[str, object],
    ) -> Row:
        result = await self._session.execute(
            text(
                f"""
                update public.uploaded_documents
                set original_filename = :original_filename,
                    stored_filename = :stored_filename,
                    storage_key = :storage_path,
                    storage_path = :storage_path,
                    content_type = :mime_type,
                    mime_type = :mime_type,
                    file_extension = :file_extension,
                    size_bytes = :size_bytes,
                    checksum_sha256 = :checksum_sha256,
                    status = 'uploading',
                    metadata = cast(:metadata as jsonb),
                    updated_at = now()
                where id = :document_id
                returning {DOCUMENT_COLUMNS}
                """
            ),
            {
                "document_id": document_id,
                "original_filename": original_filename,
                "stored_filename": stored_filename,
                "storage_path": storage_path,
                "mime_type": mime_type,
                "file_extension": file_extension,
                "size_bytes": size_bytes,
                "checksum_sha256": checksum_sha256,
                "metadata": metadata,
            },
        )
        await self._session.commit()
        return _row(result.mappings().one())

    async def mark_available(self, *, document_id: UUID, metadata: dict[str, object]) -> Row:
        result = await self._session.execute(
            text(
                f"""
                update public.uploaded_documents
                set status = 'available',
                    uploaded_at = now(),
                    metadata = cast(:metadata as jsonb),
                    updated_at = now()
                where id = :document_id
                returning {DOCUMENT_COLUMNS}
                """
            ),
            {"document_id": document_id, "metadata": metadata},
        )
        await self._session.commit()
        return _row(result.mappings().one())

    async def mark_failed(self, *, document_id: UUID, metadata: dict[str, object]) -> Row:
        result = await self._session.execute(
            text(
                f"""
                update public.uploaded_documents
                set status = 'failed',
                    metadata = cast(:metadata as jsonb),
                    updated_at = now()
                where id = :document_id
                returning {DOCUMENT_COLUMNS}
                """
            ),
            {"document_id": document_id, "metadata": metadata},
        )
        await self._session.commit()
        return _row(result.mappings().one())

    async def list_documents(
        self,
        *,
        matter_id: UUID,
        limit: int,
        offset: int,
        status: DocumentStatus | None,
    ) -> list[Row]:
        result = await self._session.execute(
            text(
                f"""
                select {DOCUMENT_COLUMNS}
                from public.uploaded_documents
                where matter_id = :matter_id
                  and status not in ('deleted', 'expired')
                  and (:status is null or status = :status)
                order by uploaded_at desc nulls last, created_at desc, id desc
                limit :limit offset :offset
                """
            ),
            {
                "matter_id": matter_id,
                "limit": limit,
                "offset": offset,
                "status": status.value if status else None,
            },
        )
        return _rows(result.mappings().all())

    async def get_document_for_user(self, *, document_id: UUID, user_id: UUID) -> Row | None:
        result = await self._session.execute(
            text(
                f"""
                select d.{DOCUMENT_COLUMNS.replace(', ', ', d.')}, om.role as current_user_role
                from public.uploaded_documents d
                join public.organization_members om on om.organization_id = d.organization_id
                where d.id = :document_id
                  and om.user_id = :user_id
                  and om.status = 'active'
                """
            ),
            {"document_id": document_id, "user_id": user_id},
        )
        record = result.mappings().one_or_none()
        return _row(record) if record else None

    async def update_document(
        self,
        *,
        document_id: UUID,
        retention_mode: str | None,
        expires_at: datetime | None,
        metadata: dict[str, object] | None,
    ) -> Row:
        result = await self._session.execute(
            text(
                f"""
                update public.uploaded_documents
                set retention_mode = coalesce(:retention_mode, retention_mode),
                    expires_at = coalesce(:expires_at, expires_at),
                    metadata = coalesce(cast(:metadata as jsonb), metadata),
                    updated_at = now()
                where id = :document_id
                returning {DOCUMENT_COLUMNS}
                """
            ),
            {
                "document_id": document_id,
                "retention_mode": retention_mode,
                "expires_at": expires_at,
                "metadata": metadata,
            },
        )
        await self._session.commit()
        return _row(result.mappings().one())

    async def soft_delete_document(self, *, document_id: UUID) -> Row:
        result = await self._session.execute(
            text(
                f"""
                update public.uploaded_documents
                set status = 'deleted',
                    deleted_at = now(),
                    updated_at = now()
                where id = :document_id
                returning {DOCUMENT_COLUMNS}
                """
            ),
            {"document_id": document_id},
        )
        await self._session.commit()
        return _row(result.mappings().one())

    async def permanently_delete_document(self, *, document_id: UUID) -> None:
        await self._session.execute(
            text("delete from public.uploaded_documents where id = :document_id"),
            {"document_id": document_id},
        )
        await self._session.commit()

    async def list_cleanup_candidates(self, *, limit: int) -> list[Row]:
        result = await self._session.execute(
            text(
                f"""
                select {DOCUMENT_COLUMNS}
                from public.uploaded_documents
                where (
                    retention_mode = 'temporary'
                    and expires_at is not null
                    and expires_at <= now()
                    and status = 'available'
                )
                or status in ('failed', 'uploading')
                order by updated_at asc, id asc
                limit :limit
                """
            ),
            {"limit": limit},
        )
        return _rows(result.mappings().all())
