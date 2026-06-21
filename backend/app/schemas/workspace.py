from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class MatterStatus(StrEnum):
    open = "open"
    pending = "pending"
    closed = "closed"
    archived = "archived"


class ConversationStatus(StrEnum):
    active = "active"
    archived = "archived"


class MessageRole(StrEnum):
    user = "user"
    assistant = "assistant"
    system = "system"
    tool = "tool"


class MessageContentType(StrEnum):
    text = "text"
    structured = "structured"
    error = "error"


class PageParams(BaseModel):
    limit: int = Field(default=25, ge=1, le=100)
    offset: int = Field(default=0, ge=0)


class MatterSort(StrEnum):
    created_at = "created_at"
    updated_at = "updated_at"
    title_ = "title"
    reference_number = "reference_number"


class MatterFilters(PageParams):
    status: MatterStatus | None = None
    jurisdiction_code: str | None = Field(default=None, max_length=20)
    matter_type: str | None = Field(default=None, max_length=100)
    created_by: UUID | None = None
    search: str | None = Field(default=None, max_length=200)
    sort_by: MatterSort = MatterSort.updated_at
    direction: str = Field(default="desc", pattern="^(asc|desc)$")


class MatterCreateRequest(BaseModel):
    organization_id: UUID
    title: str = Field(min_length=1, max_length=300)
    reference_number: str | None = Field(default=None, max_length=100)
    description: str | None = Field(default=None, max_length=5000)
    jurisdiction_code: str | None = Field(default=None, max_length=20)
    subjurisdiction_code: str | None = Field(default=None, max_length=100)
    matter_type: str | None = Field(default=None, max_length=100)
    client_name: str | None = Field(default=None, max_length=300)
    status: MatterStatus = MatterStatus.open
    metadata: dict[str, object] = Field(default_factory=dict)

    @field_validator("reference_number", "jurisdiction_code", "subjurisdiction_code", "matter_type")
    @classmethod
    def empty_to_none(cls, value: str | None) -> str | None:
        if value is None:
            return None
        trimmed = value.strip()
        return trimmed or None


class MatterUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=300)
    reference_number: str | None = Field(default=None, max_length=100)
    description: str | None = Field(default=None, max_length=5000)
    jurisdiction_code: str | None = Field(default=None, max_length=20)
    subjurisdiction_code: str | None = Field(default=None, max_length=100)
    matter_type: str | None = Field(default=None, max_length=100)
    client_name: str | None = Field(default=None, max_length=300)
    status: MatterStatus | None = None
    metadata: dict[str, object] | None = None


class MatterResponse(BaseModel):
    id: UUID
    organization_id: UUID
    title: str
    reference_number: str | None = None
    description: str | None = None
    jurisdiction_code: str | None = None
    subjurisdiction_code: str | None = None
    matter_type: str | None = None
    client_name: str | None = None
    status: MatterStatus
    opened_at: datetime
    closed_at: datetime | None = None
    created_by: UUID | None = None
    created_at: datetime
    updated_at: datetime
    metadata: dict[str, object]
    current_user_role: str | None = None


class ConversationCreateRequest(BaseModel):
    title: str | None = Field(default=None, max_length=300)
    metadata: dict[str, object] = Field(default_factory=dict)


class ConversationUpdateRequest(BaseModel):
    title: str | None = Field(default=None, max_length=300)
    status: ConversationStatus | None = None
    metadata: dict[str, object] | None = None


class ConversationResponse(BaseModel):
    id: UUID
    organization_id: UUID
    matter_id: UUID
    title: str | None = None
    status: ConversationStatus
    created_by: UUID | None = None
    created_at: datetime
    updated_at: datetime
    last_message_at: datetime | None = None
    metadata: dict[str, object]


class MessageCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content: str = Field(min_length=1, max_length=50000)
    content_type: MessageContentType = MessageContentType.text
    parent_message_id: UUID | None = None
    idempotency_key: str | None = Field(default=None, max_length=200)
    metadata: dict[str, object] = Field(default_factory=dict)


class MessageResponse(BaseModel):
    id: UUID
    organization_id: UUID
    matter_id: UUID
    conversation_id: UUID
    role: MessageRole
    content: str
    content_type: MessageContentType
    status: str
    created_by: UUID | None = None
    created_at: datetime
    updated_at: datetime
    sequence_number: int
    parent_message_id: UUID | None = None
    metadata: dict[str, object]


class AuditEventResponse(BaseModel):
    id: UUID
    organization_id: UUID | None = None
    actor_user_id: UUID | None = None
    action: str
    resource_type: str
    resource_id: UUID | None = None
    matter_id: UUID | None = None
    request_id: str | None = None
    ip_address: str | None = None
    user_agent: str | None = None
    occurred_at: datetime
    metadata: dict[str, object]
