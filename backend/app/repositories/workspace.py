from collections.abc import Sequence
from typing import Any
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.identity import Row
from app.schemas.workspace import MatterFilters, MatterSort, MatterStatus


def _row(mapping: Any) -> Row:
    return dict(mapping)


def _rows(mappings: Sequence[Any]) -> list[Row]:
    return [dict(item) for item in mappings]


MATTER_SORT_SQL: dict[MatterSort, str] = {
    MatterSort.created_at: "m.created_at",
    MatterSort.updated_at: "m.updated_at",
    MatterSort.title_: "lower(m.title)",
    MatterSort.reference_number: "lower(m.reference_number)",
}


class WorkspaceRepository:
    async def list_matters(self, *, user_id: UUID, filters: MatterFilters) -> list[Row]:
        raise NotImplementedError

    async def create_matter(
        self,
        *,
        organization_id: UUID,
        actor_user_id: UUID,
        payload: Row,
    ) -> Row:
        raise NotImplementedError

    async def get_matter_for_user(self, *, matter_id: UUID, user_id: UUID) -> Row | None:
        raise NotImplementedError

    async def update_matter(self, *, matter_id: UUID, payload: Row) -> Row:
        raise NotImplementedError

    async def archive_matter(self, *, matter_id: UUID) -> Row:
        raise NotImplementedError

    async def list_conversations(self, *, matter_id: UUID, limit: int, offset: int) -> list[Row]:
        raise NotImplementedError

    async def create_conversation(
        self,
        *,
        matter_id: UUID,
        actor_user_id: UUID,
        title: str | None,
        metadata: dict[str, object],
    ) -> Row:
        raise NotImplementedError

    async def get_conversation_for_user(
        self,
        *,
        conversation_id: UUID,
        user_id: UUID,
    ) -> Row | None:
        raise NotImplementedError

    async def update_conversation(
        self,
        *,
        conversation_id: UUID,
        title: str | None,
        status: str | None,
        metadata: dict[str, object] | None,
    ) -> Row:
        raise NotImplementedError

    async def archive_conversation(self, *, conversation_id: UUID) -> Row:
        raise NotImplementedError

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
        raise NotImplementedError

    async def list_messages(self, *, conversation_id: UUID, limit: int, offset: int) -> list[Row]:
        raise NotImplementedError

    async def get_message_for_user(self, *, message_id: UUID, user_id: UUID) -> Row | None:
        raise NotImplementedError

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
        raise NotImplementedError

    async def list_organization_audit_events(
        self,
        *,
        organization_id: UUID,
        limit: int,
        offset: int,
    ) -> list[Row]:
        raise NotImplementedError

    async def list_matter_audit_events(
        self,
        *,
        matter_id: UUID,
        limit: int,
        offset: int,
    ) -> list[Row]:
        raise NotImplementedError


class SQLAlchemyWorkspaceRepository(WorkspaceRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_matters(self, *, user_id: UUID, filters: MatterFilters) -> list[Row]:
        sort_clause = MATTER_SORT_SQL[filters.sort_by]
        direction = filters.direction
        result = await self._session.execute(
            text(
                f"""
                select m.id, m.organization_id, m.title, m.reference_number, m.description,
                       m.jurisdiction_code, m.subjurisdiction_code, m.matter_type,
                       m.client_name, m.status, m.opened_at, m.closed_at, m.created_by,
                       m.created_at, m.updated_at, m.metadata, om.role as current_user_role
                from public.matters m
                join public.organization_members om on om.organization_id = m.organization_id
                where om.user_id = :user_id
                  and om.status = 'active'
                  and (:status is null or m.status = :status)
                  and (:jurisdiction_code is null or m.jurisdiction_code = :jurisdiction_code)
                  and (:matter_type is null or m.matter_type = :matter_type)
                  and (:created_by is null or m.created_by = :created_by)
                  and (
                    :search is null
                    or m.title ilike :search_like
                    or m.reference_number ilike :search_like
                    or m.client_name ilike :search_like
                  )
                order by {sort_clause} {direction}, m.id asc
                limit :limit offset :offset
                """
            ),
            {
                "user_id": user_id,
                "status": filters.status.value if filters.status else None,
                "jurisdiction_code": filters.jurisdiction_code,
                "matter_type": filters.matter_type,
                "created_by": filters.created_by,
                "search": filters.search,
                "search_like": f"%{filters.search}%" if filters.search else None,
                "limit": filters.limit,
                "offset": filters.offset,
            },
        )
        return _rows(result.mappings().all())

    async def create_matter(
        self,
        *,
        organization_id: UUID,
        actor_user_id: UUID,
        payload: Row,
    ) -> Row:
        result = await self._session.execute(
            text(
                """
                insert into public.matters (
                    organization_id, title, reference_number, description,
                    jurisdiction_code, subjurisdiction_code, matter_type, client_name,
                    status, opened_at, closed_at, created_by, metadata
                )
                values (
                    :organization_id, :title, :reference_number, :description,
                    :jurisdiction_code, :subjurisdiction_code, :matter_type, :client_name,
                    :status, now(),
                    case when :status in ('closed', 'archived') then now() else null end,
                    :actor_user_id, cast(:metadata as jsonb)
                )
                returning id, organization_id, title, reference_number, description,
                          jurisdiction_code, subjurisdiction_code, matter_type, client_name,
                          status, opened_at, closed_at, created_by, created_at,
                          updated_at, metadata
                """
            ),
            {
                "organization_id": organization_id,
                "actor_user_id": actor_user_id,
                **payload,
            },
        )
        await self._session.commit()
        return _row(result.mappings().one())

    async def get_matter_for_user(self, *, matter_id: UUID, user_id: UUID) -> Row | None:
        result = await self._session.execute(
            text(
                """
                select m.id, m.organization_id, m.title, m.reference_number, m.description,
                       m.jurisdiction_code, m.subjurisdiction_code, m.matter_type,
                       m.client_name, m.status, m.opened_at, m.closed_at, m.created_by,
                       m.created_at, m.updated_at, m.metadata, om.role as current_user_role
                from public.matters m
                join public.organization_members om on om.organization_id = m.organization_id
                where m.id = :matter_id
                  and om.user_id = :user_id
                  and om.status = 'active'
                """
            ),
            {"matter_id": matter_id, "user_id": user_id},
        )
        record = result.mappings().one_or_none()
        return _row(record) if record else None

    async def update_matter(self, *, matter_id: UUID, payload: Row) -> Row:
        result = await self._session.execute(
            text(
                """
                update public.matters
                set title = coalesce(:title, title),
                    reference_number = coalesce(:reference_number, reference_number),
                    description = coalesce(:description, description),
                    jurisdiction_code = coalesce(:jurisdiction_code, jurisdiction_code),
                    subjurisdiction_code = coalesce(:subjurisdiction_code, subjurisdiction_code),
                    matter_type = coalesce(:matter_type, matter_type),
                    client_name = coalesce(:client_name, client_name),
                    status = coalesce(:status, status),
                    closed_at = case
                        when :status in ('closed', 'archived') and closed_at is null then now()
                        when :status in ('open', 'pending') then null
                        else closed_at
                    end,
                    metadata = coalesce(cast(:metadata as jsonb), metadata),
                    updated_at = now()
                where id = :matter_id
                returning id, organization_id, title, reference_number, description,
                          jurisdiction_code, subjurisdiction_code, matter_type, client_name,
                          status, opened_at, closed_at, created_by, created_at,
                          updated_at, metadata
                """
            ),
            {"matter_id": matter_id, **payload},
        )
        await self._session.commit()
        return _row(result.mappings().one())

    async def archive_matter(self, *, matter_id: UUID) -> Row:
        return await self.update_matter(
            matter_id=matter_id,
            payload={
                "title": None,
                "reference_number": None,
                "description": None,
                "jurisdiction_code": None,
                "subjurisdiction_code": None,
                "matter_type": None,
                "client_name": None,
                "status": MatterStatus.archived.value,
                "metadata": None,
            },
        )

    async def list_conversations(self, *, matter_id: UUID, limit: int, offset: int) -> list[Row]:
        result = await self._session.execute(
            text(
                """
                select id, organization_id, matter_id, title, status, created_by,
                       created_at, updated_at, last_message_at, metadata
                from public.conversations
                where matter_id = :matter_id
                order by coalesce(last_message_at, updated_at) desc, id asc
                limit :limit offset :offset
                """
            ),
            {"matter_id": matter_id, "limit": limit, "offset": offset},
        )
        return _rows(result.mappings().all())

    async def create_conversation(
        self,
        *,
        matter_id: UUID,
        actor_user_id: UUID,
        title: str | None,
        metadata: dict[str, object],
    ) -> Row:
        result = await self._session.execute(
            text(
                """
                insert into public.conversations (matter_id, title, status, created_by, metadata)
                values (:matter_id, :title, 'active', :actor_user_id, cast(:metadata as jsonb))
                returning id, organization_id, matter_id, title, status, created_by,
                          created_at, updated_at, last_message_at, metadata
                """
            ),
            {
                "matter_id": matter_id,
                "title": title,
                "actor_user_id": actor_user_id,
                "metadata": metadata,
            },
        )
        await self._session.commit()
        return _row(result.mappings().one())

    async def get_conversation_for_user(
        self,
        *,
        conversation_id: UUID,
        user_id: UUID,
    ) -> Row | None:
        result = await self._session.execute(
            text(
                """
                select c.id, c.organization_id, c.matter_id, c.title, c.status, c.created_by,
                       c.created_at, c.updated_at, c.last_message_at, c.metadata,
                       om.role as current_user_role
                from public.conversations c
                join public.organization_members om on om.organization_id = c.organization_id
                where c.id = :conversation_id
                  and om.user_id = :user_id
                  and om.status = 'active'
                """
            ),
            {"conversation_id": conversation_id, "user_id": user_id},
        )
        record = result.mappings().one_or_none()
        return _row(record) if record else None

    async def update_conversation(
        self,
        *,
        conversation_id: UUID,
        title: str | None,
        status: str | None,
        metadata: dict[str, object] | None,
    ) -> Row:
        result = await self._session.execute(
            text(
                """
                update public.conversations
                set title = coalesce(:title, title),
                    status = coalesce(:status, status),
                    metadata = coalesce(cast(:metadata as jsonb), metadata),
                    updated_at = now()
                where id = :conversation_id
                returning id, organization_id, matter_id, title, status, created_by,
                          created_at, updated_at, last_message_at, metadata
                """
            ),
            {
                "conversation_id": conversation_id,
                "title": title,
                "status": status,
                "metadata": metadata,
            },
        )
        await self._session.commit()
        return _row(result.mappings().one())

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
        result = await self._session.execute(
            text(
                """
                insert into public.messages (
                    conversation_id, role, content, content_type, status, created_by,
                    parent_message_id, idempotency_key, metadata
                )
                values (
                    :conversation_id, 'user', :content, :content_type, 'active',
                    :actor_user_id, :parent_message_id, :idempotency_key,
                    cast(:metadata as jsonb)
                )
                on conflict (conversation_id, idempotency_key)
                where idempotency_key is not null
                do update set idempotency_key = excluded.idempotency_key
                returning id, organization_id, matter_id, conversation_id, role, content,
                          content_type, status, created_by, created_at, updated_at,
                          sequence_number, parent_message_id, metadata
                """
            ),
            {
                "conversation_id": conversation_id,
                "actor_user_id": actor_user_id,
                "content": content,
                "content_type": content_type,
                "parent_message_id": parent_message_id,
                "idempotency_key": idempotency_key,
                "metadata": metadata,
            },
        )
        await self._session.commit()
        return _row(result.mappings().one())

    async def list_messages(self, *, conversation_id: UUID, limit: int, offset: int) -> list[Row]:
        result = await self._session.execute(
            text(
                """
                select id, organization_id, matter_id, conversation_id, role, content,
                       content_type, status, created_by, created_at, updated_at,
                       sequence_number, parent_message_id, metadata
                from public.messages
                where conversation_id = :conversation_id
                order by sequence_number asc, id asc
                limit :limit offset :offset
                """
            ),
            {"conversation_id": conversation_id, "limit": limit, "offset": offset},
        )
        return _rows(result.mappings().all())

    async def get_message_for_user(self, *, message_id: UUID, user_id: UUID) -> Row | None:
        result = await self._session.execute(
            text(
                """
                select msg.id, msg.organization_id, msg.matter_id, msg.conversation_id,
                       msg.role, msg.content, msg.content_type, msg.status, msg.created_by,
                       msg.created_at, msg.updated_at, msg.sequence_number,
                       msg.parent_message_id, msg.metadata
                from public.messages msg
                join public.organization_members om on om.organization_id = msg.organization_id
                where msg.id = :message_id
                  and om.user_id = :user_id
                  and om.status = 'active'
                """
            ),
            {"message_id": message_id, "user_id": user_id},
        )
        record = result.mappings().one_or_none()
        return _row(record) if record else None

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
        result = await self._session.execute(
            text(
                """
                insert into public.audit_events (
                    organization_id, actor_user_id, action, resource_type, resource_id,
                    matter_id, request_id, ip_address, user_agent, occurred_at,
                    event_type, status, created_by, metadata
                )
                values (
                    :organization_id, :actor_user_id, :action, :resource_type,
                    :resource_id, :matter_id, :request_id, cast(:ip_address as inet),
                    :user_agent, now(), :action, 'recorded', :actor_user_id,
                    cast(:metadata as jsonb)
                )
                returning id, organization_id, actor_user_id, action, resource_type,
                          resource_id, matter_id, request_id, ip_address::text as ip_address,
                          user_agent, occurred_at, metadata
                """
            ),
            {
                "organization_id": organization_id,
                "actor_user_id": actor_user_id,
                "action": action,
                "resource_type": resource_type,
                "resource_id": resource_id,
                "matter_id": matter_id,
                "request_id": request_id,
                "ip_address": ip_address,
                "user_agent": user_agent,
                "metadata": metadata,
            },
        )
        await self._session.commit()
        return _row(result.mappings().one())

    async def list_organization_audit_events(
        self,
        *,
        organization_id: UUID,
        limit: int,
        offset: int,
    ) -> list[Row]:
        result = await self._session.execute(
            text(
                """
                select id, organization_id, actor_user_id, action, resource_type,
                       resource_id, matter_id, request_id, ip_address::text as ip_address,
                       user_agent, occurred_at, metadata
                from public.audit_events
                where organization_id = :organization_id
                order by occurred_at desc, id desc
                limit :limit offset :offset
                """
            ),
            {"organization_id": organization_id, "limit": limit, "offset": offset},
        )
        return _rows(result.mappings().all())

    async def list_matter_audit_events(
        self,
        *,
        matter_id: UUID,
        limit: int,
        offset: int,
    ) -> list[Row]:
        result = await self._session.execute(
            text(
                """
                select id, organization_id, actor_user_id, action, resource_type,
                       resource_id, matter_id, request_id, ip_address::text as ip_address,
                       user_agent, occurred_at, metadata
                from public.audit_events
                where matter_id = :matter_id
                order by occurred_at desc, id desc
                limit :limit offset :offset
                """
            ),
            {"matter_id": matter_id, "limit": limit, "offset": offset},
        )
        return _rows(result.mappings().all())
