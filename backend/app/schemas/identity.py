from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.auth.permissions import OrganizationRole


class ProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: EmailStr | None = None
    full_name: str | None = None
    avatar_url: str | None = None
    status: str
    created_at: datetime
    updated_at: datetime


class ProfileUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, max_length=200)
    avatar_url: str | None = Field(default=None, max_length=1000)


class OrganizationResponse(BaseModel):
    id: UUID
    name: str
    status: str
    settings: dict[str, object]
    created_at: datetime
    updated_at: datetime
    created_by: UUID | None = None
    current_user_role: OrganizationRole | None = None


class OrganizationCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    settings: dict[str, object] = Field(default_factory=dict)


class OrganizationUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    settings: dict[str, object] | None = None


class OrganizationMemberResponse(BaseModel):
    organization_id: UUID
    user_id: UUID
    role: OrganizationRole
    status: str
    email: EmailStr | None = None
    full_name: str | None = None
    avatar_url: str | None = None
    created_at: datetime
    updated_at: datetime


class OrganizationMemberAddRequest(BaseModel):
    user_id: UUID
    role: OrganizationRole = OrganizationRole.viewer


class OrganizationMemberUpdateRequest(BaseModel):
    role: OrganizationRole | None = None
    status: str | None = Field(default=None, pattern="^(active|disabled|removed)$")


class AuthMeResponse(BaseModel):
    user_id: UUID
    email: EmailStr | None = None
    profile: ProfileResponse | None = None
    organizations: list[OrganizationResponse]
