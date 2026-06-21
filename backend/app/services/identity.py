from uuid import UUID

from fastapi import HTTPException, status

from app.auth.models import AuthenticatedUser
from app.auth.permissions import OrganizationPermission, OrganizationRole, role_has_permission
from app.repositories.identity import IdentityRepository, Row


class IdentityService:
    def __init__(self, repository: IdentityRepository) -> None:
        self._repository = repository

    async def require_organization_member(
        self,
        *,
        actor: AuthenticatedUser,
        organization_id: UUID,
    ) -> Row:
        membership = await self._repository.get_membership(organization_id, actor.id)
        if not membership or membership["status"] != "active":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="Organization access denied"
            )
        return membership

    async def require_organization_permission(
        self,
        *,
        actor: AuthenticatedUser,
        organization_id: UUID,
        permission: OrganizationPermission,
    ) -> Row:
        membership = await self.require_organization_member(
            actor=actor,
            organization_id=organization_id,
        )
        role = OrganizationRole(membership["role"])
        if not role_has_permission(role, permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions"
            )
        return membership

    async def get_current_user(self, actor: AuthenticatedUser) -> Row:
        return {
            "user_id": actor.id,
            "email": actor.email,
            "profile": await self._repository.get_profile(actor.id),
            "organizations": await self._repository.list_user_organizations(actor.id),
        }

    async def get_profile(self, actor: AuthenticatedUser) -> Row:
        profile = await self._repository.get_profile(actor.id)
        if not profile:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")
        return profile

    async def update_profile(
        self,
        *,
        actor: AuthenticatedUser,
        full_name: str | None,
        avatar_url: str | None,
    ) -> Row:
        await self.get_profile(actor)
        return await self._repository.update_profile(
            user_id=actor.id,
            full_name=full_name,
            avatar_url=avatar_url,
        )

    async def list_organizations(self, actor: AuthenticatedUser) -> list[Row]:
        return await self._repository.list_user_organizations(actor.id)

    async def create_organization(
        self,
        *,
        actor: AuthenticatedUser,
        name: str,
        settings: dict[str, object],
    ) -> Row:
        return await self._repository.create_organization(
            creator_user_id=actor.id,
            name=name,
            settings=settings,
        )

    async def get_organization(self, *, actor: AuthenticatedUser, organization_id: UUID) -> Row:
        organization = await self._repository.get_organization_for_user(organization_id, actor.id)
        if not organization:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found"
            )
        return organization

    async def update_organization(
        self,
        *,
        actor: AuthenticatedUser,
        organization_id: UUID,
        name: str | None,
        settings: dict[str, object] | None,
    ) -> Row:
        await self.require_organization_permission(
            actor=actor,
            organization_id=organization_id,
            permission=OrganizationPermission.manage_organization,
        )
        updated = await self._repository.update_organization(
            organization_id=organization_id,
            name=name,
            settings=settings,
        )
        membership = await self._repository.get_membership(organization_id, actor.id)
        updated["current_user_role"] = membership["role"] if membership else None
        return updated

    async def list_members(self, *, actor: AuthenticatedUser, organization_id: UUID) -> list[Row]:
        await self.require_organization_permission(
            actor=actor,
            organization_id=organization_id,
            permission=OrganizationPermission.read_members,
        )
        return await self._repository.list_members(organization_id)

    async def add_member(
        self,
        *,
        actor: AuthenticatedUser,
        organization_id: UUID,
        user_id: UUID,
        role: OrganizationRole,
    ) -> Row:
        actor_membership = await self.require_organization_permission(
            actor=actor,
            organization_id=organization_id,
            permission=OrganizationPermission.manage_members,
        )
        actor_role = OrganizationRole(actor_membership["role"])
        if role == OrganizationRole.owner and not role_has_permission(
            actor_role,
            OrganizationPermission.manage_owners,
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Owner role requires owner permissions",
            )
        if not await self._repository.profile_exists(user_id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="User profile not found"
            )
        return await self._repository.add_member(
            organization_id=organization_id,
            user_id=user_id,
            role=role,
            actor_user_id=actor.id,
        )

    async def update_member(
        self,
        *,
        actor: AuthenticatedUser,
        organization_id: UUID,
        user_id: UUID,
        role: OrganizationRole | None,
        member_status: str | None,
    ) -> Row:
        actor_membership = await self.require_organization_permission(
            actor=actor,
            organization_id=organization_id,
            permission=OrganizationPermission.manage_members,
        )
        target_membership = await self._repository.get_membership(organization_id, user_id)
        if not target_membership:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Organization member not found"
            )

        actor_role = OrganizationRole(actor_membership["role"])
        target_role = OrganizationRole(target_membership["role"])
        if user_id == actor.id and role and role != actor_role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="Users cannot change their own role"
            )
        if (
            target_role == OrganizationRole.owner or role == OrganizationRole.owner
        ) and not role_has_permission(
            actor_role,
            OrganizationPermission.manage_owners,
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Owner changes require owner permissions",
            )
        if target_role == OrganizationRole.owner and (
            role not in {None, OrganizationRole.owner} or member_status in {"disabled", "removed"}
        ):
            await self._ensure_not_final_owner(organization_id)

        return await self._repository.update_member(
            organization_id=organization_id,
            user_id=user_id,
            role=role,
            status=member_status,
        )

    async def remove_member(
        self,
        *,
        actor: AuthenticatedUser,
        organization_id: UUID,
        user_id: UUID,
    ) -> None:
        target_membership = await self._repository.get_membership(organization_id, user_id)
        if not target_membership:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Organization member not found"
            )
        target_role = OrganizationRole(target_membership["role"])

        if user_id == actor.id:
            if target_role == OrganizationRole.owner:
                await self._ensure_not_final_owner(organization_id)
            await self._repository.remove_member(organization_id=organization_id, user_id=user_id)
            return

        actor_membership = await self.require_organization_permission(
            actor=actor,
            organization_id=organization_id,
            permission=OrganizationPermission.manage_members,
        )
        actor_role = OrganizationRole(actor_membership["role"])
        if target_role == OrganizationRole.owner:
            if not role_has_permission(actor_role, OrganizationPermission.manage_owners):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Owner changes require owner permissions",
                )
            await self._ensure_not_final_owner(organization_id)

        await self._repository.remove_member(organization_id=organization_id, user_id=user_id)

    async def _ensure_not_final_owner(self, organization_id: UUID) -> None:
        if await self._repository.count_active_owners(organization_id) <= 1:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Organization must retain at least one active owner",
            )
