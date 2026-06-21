from dataclasses import dataclass
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError

from app.auth.models import AuthenticatedUser
from app.auth.permissions import OrganizationPermission, OrganizationRole, role_has_permission
from app.repositories.identity import Row
from app.repositories.workspace import WorkspaceRepository
from app.schemas.workspace import (
    ConversationCreateRequest,
    ConversationUpdateRequest,
    MatterCreateRequest,
    MatterFilters,
    MatterUpdateRequest,
    MessageCreateRequest,
)
from app.services.identity import IdentityService


@dataclass(frozen=True)
class AuditContext:
    request_id: str | None = None
    ip_address: str | None = None
    user_agent: str | None = None


STAFF_MATTER_UPDATE_FIELDS = {"status", "metadata"}


class WorkspaceService:
    def __init__(
        self,
        *,
        repository: WorkspaceRepository,
        identity: IdentityService,
    ) -> None:
        self._repository = repository
        self._identity = identity

    async def list_matters(self, *, actor: AuthenticatedUser, filters: MatterFilters) -> list[Row]:
        return await self._repository.list_matters(user_id=actor.id, filters=filters)

    async def create_matter(
        self,
        *,
        actor: AuthenticatedUser,
        payload: MatterCreateRequest,
        audit: AuditContext,
    ) -> Row:
        membership = await self._require_organization_permission(
            actor=actor,
            organization_id=payload.organization_id,
            permission=OrganizationPermission.create_matter,
            audit=audit,
        )
        data = payload.model_dump()
        data["status"] = payload.status.value
        try:
            matter = await self._repository.create_matter(
                organization_id=payload.organization_id,
                actor_user_id=actor.id,
                payload=data,
            )
        except IntegrityError as exc:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Matter reference already exists for this organization",
            ) from exc

        matter["current_user_role"] = membership["role"]
        await self._audit(
            actor=actor,
            action="matter.created",
            resource_type="matter",
            resource_id=matter["id"],
            organization_id=matter["organization_id"],
            matter_id=matter["id"],
            audit=audit,
            metadata={"status": matter["status"]},
        )
        return matter

    async def get_matter(self, *, actor: AuthenticatedUser, matter_id: UUID) -> Row:
        return await self._require_matter_permission(
            actor=actor,
            matter_id=matter_id,
            permission=OrganizationPermission.read_matter,
        )

    async def update_matter(
        self,
        *,
        actor: AuthenticatedUser,
        matter_id: UUID,
        payload: MatterUpdateRequest,
        audit: AuditContext,
    ) -> Row:
        matter = await self._require_matter_permission(
            actor=actor,
            matter_id=matter_id,
            permission=OrganizationPermission.update_matter,
            audit=audit,
        )
        role = OrganizationRole(matter["current_user_role"])
        changed_fields = {
            field
            for field, value in payload.model_dump(exclude_unset=True).items()
            if value is not None
        }
        if role == OrganizationRole.staff and not changed_fields.issubset(
            STAFF_MATTER_UPDATE_FIELDS
        ):
            await self._audit_authorization_failure(
                actor=actor,
                action="authorization.failure",
                resource_type="matter",
                resource_id=matter_id,
                organization_id=matter["organization_id"],
                matter_id=matter_id,
                audit=audit,
                metadata={"permission": "staff_operational_update"},
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Staff may update only operational matter fields",
            )

        data = payload.model_dump()
        data["status"] = payload.status.value if payload.status else None
        try:
            updated = await self._repository.update_matter(matter_id=matter_id, payload=data)
        except IntegrityError as exc:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Matter reference already exists for this organization",
            ) from exc

        updated["current_user_role"] = matter["current_user_role"]
        await self._audit(
            actor=actor,
            action="matter.updated",
            resource_type="matter",
            resource_id=matter_id,
            organization_id=updated["organization_id"],
            matter_id=matter_id,
            audit=audit,
            metadata={"fields": sorted(changed_fields)},
        )
        return updated

    async def archive_matter(
        self,
        *,
        actor: AuthenticatedUser,
        matter_id: UUID,
        audit: AuditContext,
    ) -> Row:
        matter = await self._require_matter_permission(
            actor=actor,
            matter_id=matter_id,
            permission=OrganizationPermission.archive_matter,
            audit=audit,
        )
        archived = await self._repository.archive_matter(matter_id=matter_id)
        archived["current_user_role"] = matter["current_user_role"]
        await self._audit(
            actor=actor,
            action="matter.archived",
            resource_type="matter",
            resource_id=matter_id,
            organization_id=archived["organization_id"],
            matter_id=matter_id,
            audit=audit,
            metadata={},
        )
        return archived

    async def list_conversations(
        self,
        *,
        actor: AuthenticatedUser,
        matter_id: UUID,
        limit: int,
        offset: int,
    ) -> list[Row]:
        await self._require_matter_permission(
            actor=actor,
            matter_id=matter_id,
            permission=OrganizationPermission.read_matter,
        )
        return await self._repository.list_conversations(
            matter_id=matter_id,
            limit=limit,
            offset=offset,
        )

    async def create_conversation(
        self,
        *,
        actor: AuthenticatedUser,
        matter_id: UUID,
        payload: ConversationCreateRequest,
        audit: AuditContext,
    ) -> Row:
        matter = await self._require_matter_permission(
            actor=actor,
            matter_id=matter_id,
            permission=OrganizationPermission.create_conversation,
            audit=audit,
        )
        conversation = await self._repository.create_conversation(
            matter_id=matter_id,
            actor_user_id=actor.id,
            title=payload.title,
            metadata=payload.metadata,
        )
        await self._audit(
            actor=actor,
            action="conversation.created",
            resource_type="conversation",
            resource_id=conversation["id"],
            organization_id=matter["organization_id"],
            matter_id=matter_id,
            audit=audit,
            metadata={},
        )
        return conversation

    async def get_conversation(
        self,
        *,
        actor: AuthenticatedUser,
        conversation_id: UUID,
    ) -> Row:
        conversation = await self._repository.get_conversation_for_user(
            conversation_id=conversation_id,
            user_id=actor.id,
        )
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found",
            )
        if not role_has_permission(
            OrganizationRole(conversation["current_user_role"]),
            OrganizationPermission.read_matter,
        ):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
        return conversation

    async def update_conversation(
        self,
        *,
        actor: AuthenticatedUser,
        conversation_id: UUID,
        payload: ConversationUpdateRequest,
        audit: AuditContext,
    ) -> Row:
        conversation = await self.get_conversation(actor=actor, conversation_id=conversation_id)
        role = OrganizationRole(conversation["current_user_role"])
        if not role_has_permission(role, OrganizationPermission.update_conversation):
            await self._audit_authorization_failure(
                actor=actor,
                action="authorization.failure",
                resource_type="conversation",
                resource_id=conversation_id,
                organization_id=conversation["organization_id"],
                matter_id=conversation["matter_id"],
                audit=audit,
                metadata={"permission": OrganizationPermission.update_conversation.value},
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        updated = await self._repository.update_conversation(
            conversation_id=conversation_id,
            title=payload.title,
            status=payload.status.value if payload.status else None,
            metadata=payload.metadata,
        )
        await self._audit(
            actor=actor,
            action="conversation.updated"
            if payload.status is None or payload.status.value != "archived"
            else "conversation.archived",
            resource_type="conversation",
            resource_id=conversation_id,
            organization_id=updated["organization_id"],
            matter_id=updated["matter_id"],
            audit=audit,
            metadata={"renamed": payload.title is not None},
        )
        return updated

    async def archive_conversation(
        self,
        *,
        actor: AuthenticatedUser,
        conversation_id: UUID,
        audit: AuditContext,
    ) -> Row:
        conversation = await self.get_conversation(actor=actor, conversation_id=conversation_id)
        role = OrganizationRole(conversation["current_user_role"])
        if not role_has_permission(role, OrganizationPermission.update_conversation):
            await self._audit_authorization_failure(
                actor=actor,
                action="authorization.failure",
                resource_type="conversation",
                resource_id=conversation_id,
                organization_id=conversation["organization_id"],
                matter_id=conversation["matter_id"],
                audit=audit,
                metadata={"permission": OrganizationPermission.update_conversation.value},
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        archived = await self._repository.archive_conversation(conversation_id=conversation_id)
        await self._audit(
            actor=actor,
            action="conversation.archived",
            resource_type="conversation",
            resource_id=conversation_id,
            organization_id=archived["organization_id"],
            matter_id=archived["matter_id"],
            audit=audit,
            metadata={},
        )
        return archived

    async def create_user_message(
        self,
        *,
        actor: AuthenticatedUser,
        conversation_id: UUID,
        payload: MessageCreateRequest,
        audit: AuditContext,
    ) -> Row:
        conversation = await self.get_conversation(actor=actor, conversation_id=conversation_id)
        role = OrganizationRole(conversation["current_user_role"])
        if not role_has_permission(role, OrganizationPermission.create_user_message):
            await self._audit_authorization_failure(
                actor=actor,
                action="authorization.failure",
                resource_type="conversation",
                resource_id=conversation_id,
                organization_id=conversation["organization_id"],
                matter_id=conversation["matter_id"],
                audit=audit,
                metadata={"permission": OrganizationPermission.create_user_message.value},
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        message = await self._repository.create_user_message(
            conversation_id=conversation_id,
            actor_user_id=actor.id,
            content=payload.content,
            content_type=payload.content_type.value,
            parent_message_id=payload.parent_message_id,
            idempotency_key=payload.idempotency_key,
            metadata=payload.metadata,
        )
        await self._audit(
            actor=actor,
            action="message.created",
            resource_type="message",
            resource_id=message["id"],
            organization_id=message["organization_id"],
            matter_id=message["matter_id"],
            audit=audit,
            metadata={
                "conversation_id": str(conversation_id),
                "role": "user",
                "content_type": message["content_type"],
            },
        )
        return message

    async def list_messages(
        self,
        *,
        actor: AuthenticatedUser,
        conversation_id: UUID,
        limit: int,
        offset: int,
    ) -> list[Row]:
        await self.get_conversation(actor=actor, conversation_id=conversation_id)
        return await self._repository.list_messages(
            conversation_id=conversation_id,
            limit=limit,
            offset=offset,
        )

    async def get_message(self, *, actor: AuthenticatedUser, message_id: UUID) -> Row:
        message = await self._repository.get_message_for_user(
            message_id=message_id,
            user_id=actor.id,
        )
        if not message:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Message not found")
        return message

    async def list_organization_audit_events(
        self,
        *,
        actor: AuthenticatedUser,
        organization_id: UUID,
        limit: int,
        offset: int,
        audit: AuditContext,
    ) -> list[Row]:
        await self._require_organization_permission(
            actor=actor,
            organization_id=organization_id,
            permission=OrganizationPermission.read_organization_audit,
            audit=audit,
        )
        return await self._repository.list_organization_audit_events(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
        )

    async def list_matter_audit_events(
        self,
        *,
        actor: AuthenticatedUser,
        matter_id: UUID,
        limit: int,
        offset: int,
        audit: AuditContext,
    ) -> list[Row]:
        await self._require_matter_permission(
            actor=actor,
            matter_id=matter_id,
            permission=OrganizationPermission.read_matter_audit,
            audit=audit,
        )
        return await self._repository.list_matter_audit_events(
            matter_id=matter_id,
            limit=limit,
            offset=offset,
        )

    async def _require_organization_permission(
        self,
        *,
        actor: AuthenticatedUser,
        organization_id: UUID,
        permission: OrganizationPermission,
        audit: AuditContext,
    ) -> Row:
        membership = await self._identity.require_organization_member(
            actor=actor,
            organization_id=organization_id,
        )
        role = OrganizationRole(membership["role"])
        if not role_has_permission(role, permission):
            await self._audit_authorization_failure(
                actor=actor,
                action="authorization.failure",
                resource_type="organization",
                resource_id=organization_id,
                organization_id=organization_id,
                matter_id=None,
                audit=audit,
                metadata={"permission": permission.value},
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return membership

    async def _require_matter_permission(
        self,
        *,
        actor: AuthenticatedUser,
        matter_id: UUID,
        permission: OrganizationPermission,
        audit: AuditContext | None = None,
    ) -> Row:
        matter = await self._repository.get_matter_for_user(matter_id=matter_id, user_id=actor.id)
        if not matter:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Matter not found")
        role = OrganizationRole(matter["current_user_role"])
        if not role_has_permission(role, permission):
            if audit:
                await self._audit_authorization_failure(
                    actor=actor,
                    action="authorization.failure",
                    resource_type="matter",
                    resource_id=matter_id,
                    organization_id=matter["organization_id"],
                    matter_id=matter_id,
                    audit=audit,
                    metadata={"permission": permission.value},
                )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return matter

    async def _audit(
        self,
        *,
        actor: AuthenticatedUser,
        action: str,
        resource_type: str,
        resource_id: UUID | None,
        organization_id: UUID | None,
        matter_id: UUID | None,
        audit: AuditContext,
        metadata: dict[str, object],
    ) -> None:
        await self._repository.create_audit_event(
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

    async def _audit_authorization_failure(
        self,
        *,
        actor: AuthenticatedUser,
        action: str,
        resource_type: str,
        resource_id: UUID | None,
        organization_id: UUID | None,
        matter_id: UUID | None,
        audit: AuditContext,
        metadata: dict[str, object],
    ) -> None:
        await self._audit(
            actor=actor,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            organization_id=organization_id,
            matter_id=matter_id,
            audit=audit,
            metadata=metadata,
        )
