from uuid import UUID

from pydantic import BaseModel, EmailStr


class AuthenticatedUser(BaseModel):
    id: UUID
    email: EmailStr | None = None
    access_token_id: str | None = None
