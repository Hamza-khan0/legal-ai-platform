from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy.exc import IntegrityError

from app.auth.permissions import OrganizationRole
from app.repositories.identity import IdentityRepository, Row
from app.repositories.workspace import WorkspaceRepository
from app.schemas.workspace import MatterFilters


def now() -> datetime:
    return datetime.now(tz=UTC)


class FakeIdentityRepository(IdentityRepository):
    def __init__(self) -> None:
        self.profiles: dict[UUID, Row] = {}
        self.organizations: dict[UUID, Row] = {}
        self.memberships: dict[tuple[UUID, UUID], Row] = {}

    def add_profile(self, user_id: UUID, email: str = "user@example.com") -> None:
        timestamp = now()
        self.profiles[user_id] = {
            "id": user_id,
            "email": email,
            "full_name": None,
            "avatar_url": None,
            "status": "active",
            "created_at": timestamp,
            "updated_at": timestamp,
        }

    async def get_profile(self, user_id: UUID) -> Row | None:
        return self.profiles.get(user_id)

    async def update_profile(
        self,
        *,
        user_id: UUID,
        full_name: str | None,
        avatar_url: str | None,
    ) -> Row:
        profile = self.profiles[user_id]
        if full_name is not None:
            profile["full_name"] = full_name
        if avatar_url is not None:
            profile["avatar_url"] = avatar_url
        profile["updated_at"] = now()
        return profile

    async def list_user_organizations(self, user_id: UUID) -> list[Row]:
        organizations: list[Row] = []
        for (organization_id, member_user_id), membership in self.memberships.items():
            if member_user_id == user_id and membership["status"] == "active":
                organization = dict(self.organizations[organization_id])
                organization["current_user_role"] = membership["role"]
                organizations.append(organization)
        return organizations

    async def get_organization_for_user(self, organization_id: UUID, user_id: UUID) -> Row | None:
        membership = self.memberships.get((organization_id, user_id))
        if not membership or membership["status"] != "active":
            return None
        organization = dict(self.organizations[organization_id])
        organization["current_user_role"] = membership["role"]
        return organization

    async def get_membership(self, organization_id: UUID, user_id: UUID) -> Row | None:
        return self.memberships.get((organization_id, user_id))

    async def create_organization(
        self,
        *,
        creator_user_id: UUID,
        name: str,
        settings: dict[str, object],
    ) -> Row:
        organization_id = uuid4()
        timestamp = now()
        organization = {
            "id": organization_id,
            "name": name,
            "status": "active",
            "settings": settings,
            "created_at": timestamp,
            "updated_at": timestamp,
            "created_by": creator_user_id,
            "current_user_role": OrganizationRole.owner,
        }
        self.organizations[organization_id] = organization
        self.memberships[(organization_id, creator_user_id)] = {
            "organization_id": organization_id,
            "user_id": creator_user_id,
            "role": OrganizationRole.owner,
            "status": "active",
            "created_at": timestamp,
            "updated_at": timestamp,
        }
        return organization

    async def update_organization(
        self,
        *,
        organization_id: UUID,
        name: str | None,
        settings: dict[str, object] | None,
    ) -> Row:
        organization = self.organizations[organization_id]
        if name is not None:
            organization["name"] = name
        if settings is not None:
            organization["settings"] = settings
        organization["updated_at"] = now()
        return organization

    async def list_members(self, organization_id: UUID) -> list[Row]:
        members: list[Row] = []
        for (member_organization_id, user_id), membership in self.memberships.items():
            if member_organization_id == organization_id:
                profile = self.profiles.get(user_id, {})
                members.append(
                    {
                        **membership,
                        "email": profile.get("email"),
                        "full_name": profile.get("full_name"),
                        "avatar_url": profile.get("avatar_url"),
                    }
                )
        return members

    async def profile_exists(self, user_id: UUID) -> bool:
        return user_id in self.profiles

    async def add_member(
        self,
        *,
        organization_id: UUID,
        user_id: UUID,
        role: OrganizationRole,
        actor_user_id: UUID,
    ) -> Row:
        timestamp = now()
        membership = {
            "organization_id": organization_id,
            "user_id": user_id,
            "role": role,
            "status": "active",
            "created_at": timestamp,
            "updated_at": timestamp,
        }
        self.memberships[(organization_id, user_id)] = membership
        return dict(membership)

    async def update_member(
        self,
        *,
        organization_id: UUID,
        user_id: UUID,
        role: OrganizationRole | None,
        status: str | None,
    ) -> Row:
        membership = self.memberships[(organization_id, user_id)]
        if role is not None:
            membership["role"] = role
        if status is not None:
            membership["status"] = status
        membership["updated_at"] = now()
        return dict(membership)

    async def remove_member(self, *, organization_id: UUID, user_id: UUID) -> None:
        del self.memberships[(organization_id, user_id)]

    async def count_active_owners(self, organization_id: UUID) -> int:
        return sum(
            1
            for (member_organization_id, _), membership in self.memberships.items()
            if member_organization_id == organization_id
            and membership["role"] == OrganizationRole.owner
            and membership["status"] == "active"
        )


class DuplicateReferenceError(Exception):
    pass


class FakeWorkspaceRepository(WorkspaceRepository):
    def __init__(self, identity: FakeIdentityRepository) -> None:
        self.identity = identity
        self.matters: dict[UUID, Row] = {}
        self.conversations: dict[UUID, Row] = {}
        self.messages: dict[UUID, Row] = {}
        self.audit_events: list[Row] = []

    async def list_matters(self, *, user_id: UUID, filters: MatterFilters) -> list[Row]:
        rows: list[Row] = []
        for matter in self.matters.values():
            membership = self.identity.memberships.get((matter["organization_id"], user_id))
            if not membership or membership["status"] != "active":
                continue
            if filters.status and matter["status"] != filters.status:
                continue
            if (
                filters.jurisdiction_code
                and matter["jurisdiction_code"] != filters.jurisdiction_code
            ):
                continue
            if filters.matter_type and matter["matter_type"] != filters.matter_type:
                continue
            if filters.created_by and matter["created_by"] != filters.created_by:
                continue
            if filters.search:
                searchable = " ".join(
                    str(matter.get(key) or "")
                    for key in ["title", "reference_number", "client_name"]
                ).lower()
                if filters.search.lower() not in searchable:
                    continue
            row = dict(matter)
            row["current_user_role"] = membership["role"]
            rows.append(row)
        rows.sort(key=lambda item: item["updated_at"], reverse=filters.direction == "desc")
        return rows[filters.offset : filters.offset + filters.limit]

    async def create_matter(
        self,
        *,
        organization_id: UUID,
        actor_user_id: UUID,
        payload: Row,
    ) -> Row:
        reference_number = payload.get("reference_number")
        if reference_number:
            for matter in self.matters.values():
                if (
                    matter["organization_id"] == organization_id
                    and matter.get("reference_number", "").lower() == reference_number.lower()
                    and matter["status"] != "archived"
                ):
                    raise IntegrityError(
                        "duplicate matter reference", {}, DuplicateReferenceError()
                    )
        timestamp = now()
        matter_id = uuid4()
        matter = {
            "id": matter_id,
            "organization_id": organization_id,
            "title": payload["title"],
            "reference_number": reference_number,
            "description": payload.get("description"),
            "jurisdiction_code": payload.get("jurisdiction_code"),
            "subjurisdiction_code": payload.get("subjurisdiction_code"),
            "matter_type": payload.get("matter_type"),
            "client_name": payload.get("client_name"),
            "status": payload["status"],
            "opened_at": timestamp,
            "closed_at": timestamp if payload["status"] in {"closed", "archived"} else None,
            "created_by": actor_user_id,
            "created_at": timestamp,
            "updated_at": timestamp,
            "metadata": payload.get("metadata", {}),
        }
        self.matters[matter_id] = matter
        return dict(matter)

    async def get_matter_for_user(self, *, matter_id: UUID, user_id: UUID) -> Row | None:
        matter = self.matters.get(matter_id)
        if not matter:
            return None
        membership = self.identity.memberships.get((matter["organization_id"], user_id))
        if not membership or membership["status"] != "active":
            return None
        row = dict(matter)
        row["current_user_role"] = membership["role"]
        return row

    async def update_matter(self, *, matter_id: UUID, payload: Row) -> Row:
        matter = self.matters[matter_id]
        reference_number = payload.get("reference_number")
        if reference_number:
            for other_id, other in self.matters.items():
                if (
                    other_id != matter_id
                    and other["organization_id"] == matter["organization_id"]
                    and other.get("reference_number", "").lower() == reference_number.lower()
                    and other["status"] != "archived"
                ):
                    raise IntegrityError(
                        "duplicate matter reference", {}, DuplicateReferenceError()
                    )
        for key, value in payload.items():
            if value is not None and key in matter:
                matter[key] = value
        if matter["status"] in {"closed", "archived"} and matter["closed_at"] is None:
            matter["closed_at"] = now()
        if matter["status"] in {"open", "pending"}:
            matter["closed_at"] = None
        matter["updated_at"] = now()
        return dict(matter)

    async def archive_matter(self, *, matter_id: UUID) -> Row:
        return await self.update_matter(matter_id=matter_id, payload={"status": "archived"})

    async def list_conversations(self, *, matter_id: UUID, limit: int, offset: int) -> list[Row]:
        rows = [dict(row) for row in self.conversations.values() if row["matter_id"] == matter_id]
        rows.sort(key=lambda item: item["updated_at"], reverse=True)
        return rows[offset : offset + limit]

    async def create_conversation(
        self,
        *,
        matter_id: UUID,
        actor_user_id: UUID,
        title: str | None,
        metadata: dict[str, object],
    ) -> Row:
        matter = self.matters[matter_id]
        timestamp = now()
        conversation_id = uuid4()
        conversation = {
            "id": conversation_id,
            "organization_id": matter["organization_id"],
            "matter_id": matter_id,
            "title": title,
            "status": "active",
            "created_by": actor_user_id,
            "created_at": timestamp,
            "updated_at": timestamp,
            "last_message_at": None,
            "metadata": metadata,
        }
        self.conversations[conversation_id] = conversation
        return dict(conversation)

    async def get_conversation_for_user(
        self,
        *,
        conversation_id: UUID,
        user_id: UUID,
    ) -> Row | None:
        conversation = self.conversations.get(conversation_id)
        if not conversation:
            return None
        membership = self.identity.memberships.get((conversation["organization_id"], user_id))
        if not membership or membership["status"] != "active":
            return None
        row = dict(conversation)
        row["current_user_role"] = membership["role"]
        return row

    async def update_conversation(
        self,
        *,
        conversation_id: UUID,
        title: str | None,
        status: str | None,
        metadata: dict[str, object] | None,
    ) -> Row:
        conversation = self.conversations[conversation_id]
        if title is not None:
            conversation["title"] = title
        if status is not None:
            conversation["status"] = status
        if metadata is not None:
            conversation["metadata"] = metadata
        conversation["updated_at"] = now()
        return dict(conversation)

    async def archive_conversation(self, *, conversation_id: UUID) -> Row:
        return await self.update_conversation(
            conversation_id=conversation_id,
            title=None,
            status="archived",
            metadata=None,
        )

    async def create_user_message(
        self,
        *,
        conversation_id: UUID,
        actor_user_id: UUID,
        content: str,
        content_type: str,
        parent_message_id: UUID | None,
        idempotency_key: str | None,
        metadata: dict[str, object],
    ) -> Row:
        conversation = self.conversations[conversation_id]
        sequence = (
            max(
                (
                    int(message["sequence_number"])
                    for message in self.messages.values()
                    if message["conversation_id"] == conversation_id
                ),
                default=0,
            )
            + 1
        )
        timestamp = now()
        message_id = uuid4()
        message = {
            "id": message_id,
            "organization_id": conversation["organization_id"],
            "matter_id": conversation["matter_id"],
            "conversation_id": conversation_id,
            "role": "user",
            "content": content,
            "content_type": content_type,
            "status": "active",
            "created_by": actor_user_id,
            "created_at": timestamp,
            "updated_at": timestamp,
            "sequence_number": sequence,
            "parent_message_id": parent_message_id,
            "metadata": metadata,
        }
        self.messages[message_id] = message
        conversation["last_message_at"] = timestamp
        conversation["updated_at"] = timestamp
        return dict(message)

    async def list_messages(self, *, conversation_id: UUID, limit: int, offset: int) -> list[Row]:
        rows = [
            dict(row) for row in self.messages.values() if row["conversation_id"] == conversation_id
        ]
        rows.sort(key=lambda item: item["sequence_number"])
        return rows[offset : offset + limit]

    async def get_message_for_user(self, *, message_id: UUID, user_id: UUID) -> Row | None:
        message = self.messages.get(message_id)
        if not message:
            return None
        membership = self.identity.memberships.get((message["organization_id"], user_id))
        if not membership or membership["status"] != "active":
            return None
        return dict(message)

    async def create_audit_event(
        self,
        *,
        organization_id: UUID | None,
        actor_user_id: UUID | None,
        action: str,
        resource_type: str,
        resource_id: UUID | None,
        matter_id: UUID | None,
        request_id: str | None,
        ip_address: str | None,
        user_agent: str | None,
        metadata: dict[str, object],
    ) -> Row:
        timestamp = now()
        event = {
            "id": uuid4(),
            "organization_id": organization_id,
            "actor_user_id": actor_user_id,
            "action": action,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "matter_id": matter_id,
            "request_id": request_id,
            "ip_address": ip_address,
            "user_agent": user_agent,
            "occurred_at": timestamp,
            "metadata": metadata,
        }
        self.audit_events.append(event)
        return dict(event)

    async def list_organization_audit_events(
        self,
        *,
        organization_id: UUID,
        limit: int,
        offset: int,
    ) -> list[Row]:
        rows = [dict(row) for row in self.audit_events if row["organization_id"] == organization_id]
        rows.sort(key=lambda item: item["occurred_at"], reverse=True)
        return rows[offset : offset + limit]

    async def list_matter_audit_events(
        self,
        *,
        matter_id: UUID,
        limit: int,
        offset: int,
    ) -> list[Row]:
        rows = [dict(row) for row in self.audit_events if row["matter_id"] == matter_id]
        rows.sort(key=lambda item: item["occurred_at"], reverse=True)
        return rows[offset : offset + limit]
