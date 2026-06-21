from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, Field


class DocumentStatus(StrEnum):
    pending = "pending"
    uploading = "uploading"
    available = "available"
    failed = "failed"
    quarantined = "quarantined"
    deleted = "deleted"
    expired = "expired"


class RetentionMode(StrEnum):
    temporary = "temporary"
    matter = "matter"
    organization = "organization"


class DocumentUpdateRequest(BaseModel):
    retention_mode: RetentionMode | None = None
    metadata: dict[str, object] | None = None


class DocumentResponse(BaseModel):
    id: UUID
    organization_id: UUID
    matter_id: UUID
    uploaded_by: UUID | None = None
    original_filename: str
    stored_filename: str
    storage_bucket: str
    mime_type: str
    file_extension: str
    size_bytes: int
    checksum_sha256: str | None = None
    status: DocumentStatus
    retention_mode: RetentionMode
    expires_at: datetime | None = None
    uploaded_at: datetime | None = None
    deleted_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    metadata: dict[str, object]


class DocumentDownloadResponse(BaseModel):
    document_id: UUID
    expires_in_seconds: int = Field(gt=0, le=900)
    download_url: str


class DocumentListFilters(BaseModel):
    limit: int = Field(default=25, ge=1, le=100)
    offset: int = Field(default=0, ge=0)
    status: DocumentStatus | None = None
