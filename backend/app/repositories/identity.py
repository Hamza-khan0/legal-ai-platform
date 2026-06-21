from collections.abc import Sequence
from typing import Any
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.permissions import OrganizationRole

Row = dict[str, Any]


class IdentityRepository:
    async def get_profile(self, user_id: UUID) -> Row | None:
        raise NotImplementedError

    async def update_profile(
        self,
        *,
        user_id: UUID,
        full_name: str | None,
        avatar_url: str | None,
    ) -> Row:
        raise NotImplementedError

    async def list_user_organizations(self, user_id: UUID) -> list[Row]:
        raise NotImplementedError

    async def get_organization_for_user(self, organization_id: UUID, user_id: UUID) -> Row | None:
        raise NotImplementedError

    async def get_membership(self, organization_id: UUID, user_id: UUID) -> Row | None:
        raise NotImplementedError

    async def create_organization(
        self,
        *,
        creator_user_id: UUID,
        name: str,
        settings: dict[str, object],
    ) -> Row:
        raise NotImplementedError

    async def update_organization(
        self,
        *,
        organization_id: UUID,
        name: str | None,
        settings: dict[str, object] | None,
    ) -> Row:
        raise NotImplementedError

    async def list_members(self, organization_id: UUID) -> list[Row]:
        raise NotImplementedError

    async def profile_exists(self, user_id: UUID) -> bool:
        raise NotImplementedError

    async def add_member(
        self,
        *,
        organization_id: UUID,
        user_id: UUID,
        role: OrganizationRole,
        actor_user_id: UUID,
    ) -> Row:
        raise NotImplementedError

    async def update_member(
        self,
        *,
        organization_id: UUID,
        user_id: UUID,
        role: OrganizationRole | None,
        status: str | None,
    ) -> Row:
        raise NotImplementedError

    async def remove_member(self, *, organization_id: UUID, user_id: UUID) -> None:
        raise NotImplementedError

    async def count_active_owners(self, organization_id: UUID) -> int:
        raise NotImplementedError


def _row(mapping: Any) -> Row:
    return dict(mapping)


def _rows(mappings: Sequence[Any]) -> list[Row]:
    return [dict(item) for item in mappings]


class SQLAlchemyIdentityRepository(IdentityRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_profile(self, user_id: UUID) -> Row | None:
        result = await self._session.execute(
            text(
                """
                select id, email, full_name, avatar_url, status, created_at, updated_at
                from public.profiles
                where id = :user_id
                """
            ),
            {"user_id": user_id},
        )
        record = result.mappings().one_or_none()
        return _row(record) if record else None

    async def update_profile(
        self,
        *,
        user_id: UUID,
        full_name: str | None,
        avatar_url: str | None,
    ) -> Row:
        result = await self._session.execute(
            text(
                """
                update public.profiles
                set full_name = coalesce(:full_name, full_name),
                    avatar_url = coalesce(:avatar_url, avatar_url),
                    updated_at = now()
                where id = :user_id
                returning id, email, full_name, avatar_url, status, created_at, updated_at
                """
            ),
            {"user_id": user_id, "full_name": full_name, "avatar_url": avatar_url},
        )
        await self._session.commit()
        return _row(result.mappings().one())

    async def list_user_organizations(self, user_id: UUID) -> list[Row]:
        result = await self._session.execute(
            text(
                """
                select o.id, o.name, o.status, o.settings, o.created_at, o.updated_at,
                       o.created_by, om.role as current_user_role
                from public.organizations o
                join public.organization_members om on om.organization_id = o.id
                where om.user_id = :user_id
                  and om.status = 'active'
                  and o.status = 'active'
                order by o.created_at asc
                """
            ),
            {"user_id": user_id},
        )
        return _rows(result.mappings().all())

    async def get_organization_for_user(self, organization_id: UUID, user_id: UUID) -> Row | None:
        result = await self._session.execute(
            text(
                """
                select o.id, o.name, o.status, o.settings, o.created_at, o.updated_at,
                       o.created_by, om.role as current_user_role
                from public.organizations o
                join public.organization_members om on om.organization_id = o.id
                where o.id = :organization_id
                  and om.user_id = :user_id
                  and om.status = 'active'
                """
            ),
            {"organization_id": organization_id, "user_id": user_id},
        )
        record = result.mappings().one_or_none()
        return _row(record) if record else None

    async def get_membership(self, organization_id: UUID, user_id: UUID) -> Row | None:
        result = await self._session.execute(
            text(
                """
                select organization_id, user_id, role, status, created_at, updated_at
                from public.organization_members
                where organization_id = :organization_id
                  and user_id = :user_id
                """
            ),
            {"organization_id": organization_id, "user_id": user_id},
        )
        record = result.mappings().one_or_none()
        return _row(record) if record else None

    async def create_organization(
        self,
        *,
        creator_user_id: UUID,
        name: str,
        settings: dict[str, object],
    ) -> Row:
        async with self._session.begin():
            organization_result = await self._session.execute(
                text(
                    """
                    insert into public.organizations (name, settings, created_by)
                    values (:name, cast(:settings as jsonb), :creator_user_id)
                    returning id, name, status, settings, created_at, updated_at, created_by
                    """
                ),
                {
                    "name": name,
                    "settings": settings,
                    "creator_user_id": creator_user_id,
                },
            )
            organization = _row(organization_result.mappings().one())
            await self._session.execute(
                text(
                    """
                    insert into public.organization_members (
                        organization_id,
                        user_id,
                        role,
                        status,
                        created_by
                    )
                    values (:organization_id, :user_id, 'owner', 'active', :user_id)
                    """
                ),
                {"organization_id": organization["id"], "user_id": creator_user_id},
            )
        organization["current_user_role"] = OrganizationRole.owner
        return organization

    async def update_organization(
        self,
        *,
        organization_id: UUID,
        name: str | None,
        settings: dict[str, object] | None,
    ) -> Row:
        result = await self._session.execute(
            text(
                """
                update public.organizations
                set name = coalesce(:name, name),
                    settings = coalesce(cast(:settings as jsonb), settings),
                    updated_at = now()
                where id = :organization_id
                returning id, name, status, settings, created_at, updated_at, created_by
                """
            ),
            {"organization_id": organization_id, "name": name, "settings": settings},
        )
        await self._session.commit()
        return _row(result.mappings().one())

    async def list_members(self, organization_id: UUID) -> list[Row]:
        result = await self._session.execute(
            text(
                """
                select om.organization_id, om.user_id, om.role, om.status,
                       om.created_at, om.updated_at,
                       p.email, p.full_name, p.avatar_url
                from public.organization_members om
                left join public.profiles p on p.id = om.user_id
                where om.organization_id = :organization_id
                order by om.created_at asc
                """
            ),
            {"organization_id": organization_id},
        )
        return _rows(result.mappings().all())

    async def profile_exists(self, user_id: UUID) -> bool:
        result = await self._session.execute(
            text("select exists(select 1 from public.profiles where id = :user_id)"),
            {"user_id": user_id},
        )
        return bool(result.scalar_one())

    async def add_member(
        self,
        *,
        organization_id: UUID,
        user_id: UUID,
        role: OrganizationRole,
        actor_user_id: UUID,
    ) -> Row:
        result = await self._session.execute(
            text(
                """
                insert into public.organization_members (
                    organization_id,
                    user_id,
                    role,
                    status,
                    created_by
                )
                values (:organization_id, :user_id, :role, 'active', :actor_user_id)
                on conflict (organization_id, user_id) do update
                set role = excluded.role,
                    status = 'active',
                    updated_at = now()
                returning organization_id, user_id, role, status, created_at, updated_at
                """
            ),
            {
                "organization_id": organization_id,
                "user_id": user_id,
                "role": role.value,
                "actor_user_id": actor_user_id,
            },
        )
        await self._session.commit()
        return _row(result.mappings().one())

    async def update_member(
        self,
        *,
        organization_id: UUID,
        user_id: UUID,
        role: OrganizationRole | None,
        status: str | None,
    ) -> Row:
        result = await self._session.execute(
            text(
                """
                update public.organization_members
                set role = coalesce(:role, role),
                    status = coalesce(:status, status),
                    updated_at = now()
                where organization_id = :organization_id
                  and user_id = :user_id
                returning organization_id, user_id, role, status, created_at, updated_at
                """
            ),
            {
                "organization_id": organization_id,
                "user_id": user_id,
                "role": role.value if role else None,
                "status": status,
            },
        )
        await self._session.commit()
        return _row(result.mappings().one())

    async def remove_member(self, *, organization_id: UUID, user_id: UUID) -> None:
        await self._session.execute(
            text(
                """
                delete from public.organization_members
                where organization_id = :organization_id
                  and user_id = :user_id
                """
            ),
            {"organization_id": organization_id, "user_id": user_id},
        )
        await self._session.commit()

    async def count_active_owners(self, organization_id: UUID) -> int:
        result = await self._session.execute(
            text(
                """
                select count(*)
                from public.organization_members
                where organization_id = :organization_id
                  and role = 'owner'
                  and status = 'active'
                """
            ),
            {"organization_id": organization_id},
        )
        return int(result.scalar_one())
