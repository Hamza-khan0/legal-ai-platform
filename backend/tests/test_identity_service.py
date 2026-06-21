from uuid import UUID, uuid4

import pytest
from fastapi import HTTPException

from app.auth.models import AuthenticatedUser
from app.auth.permissions import OrganizationRole
from app.services.identity import IdentityService
from tests.fakes import FakeIdentityRepository


@pytest.fixture
def repository() -> FakeIdentityRepository:
    return FakeIdentityRepository()


@pytest.fixture
def service(repository: FakeIdentityRepository) -> IdentityService:
    return IdentityService(repository)


def actor(user_id: UUID | None = None) -> AuthenticatedUser:
    return AuthenticatedUser(id=user_id or uuid4(), email="actor@example.com")


@pytest.mark.asyncio
async def test_organization_creation_creates_owner_membership(
    service: IdentityService,
    repository: FakeIdentityRepository,
) -> None:
    current_user = actor()
    repository.add_profile(current_user.id)

    organization = await service.create_organization(
        actor=current_user,
        name="Firm",
        settings={"timezone": "UTC"},
    )

    membership = await repository.get_membership(organization["id"], current_user.id)
    assert organization["current_user_role"] == OrganizationRole.owner
    assert membership is not None
    assert membership["role"] == OrganizationRole.owner


@pytest.mark.asyncio
async def test_cross_organization_access_is_blocked(
    service: IdentityService,
    repository: FakeIdentityRepository,
) -> None:
    owner = actor()
    outsider = actor()
    repository.add_profile(owner.id)
    repository.add_profile(outsider.id)
    organization = await service.create_organization(actor=owner, name="Firm", settings={})

    with pytest.raises(HTTPException) as exc:
        await service.get_organization(actor=outsider, organization_id=organization["id"])

    assert exc.value.status_code == 404


@pytest.mark.asyncio
async def test_admin_cannot_promote_member_to_owner(
    service: IdentityService,
    repository: FakeIdentityRepository,
) -> None:
    owner = actor()
    admin = actor()
    member = actor()
    for user in [owner, admin, member]:
        repository.add_profile(user.id)
    organization = await service.create_organization(actor=owner, name="Firm", settings={})
    await service.add_member(
        actor=owner,
        organization_id=organization["id"],
        user_id=admin.id,
        role=OrganizationRole.admin,
    )
    await service.add_member(
        actor=owner,
        organization_id=organization["id"],
        user_id=member.id,
        role=OrganizationRole.viewer,
    )

    with pytest.raises(HTTPException) as exc:
        await service.update_member(
            actor=admin,
            organization_id=organization["id"],
            user_id=member.id,
            role=OrganizationRole.owner,
            member_status=None,
        )

    assert exc.value.status_code == 403


@pytest.mark.asyncio
async def test_user_cannot_self_promote(
    service: IdentityService,
    repository: FakeIdentityRepository,
) -> None:
    owner = actor()
    staff = actor()
    repository.add_profile(owner.id)
    repository.add_profile(staff.id)
    organization = await service.create_organization(actor=owner, name="Firm", settings={})
    await service.add_member(
        actor=owner,
        organization_id=organization["id"],
        user_id=staff.id,
        role=OrganizationRole.staff,
    )

    with pytest.raises(HTTPException) as exc:
        await service.update_member(
            actor=staff,
            organization_id=organization["id"],
            user_id=staff.id,
            role=OrganizationRole.admin,
            member_status=None,
        )

    assert exc.value.status_code == 403


@pytest.mark.asyncio
async def test_final_owner_cannot_leave_organization(
    service: IdentityService,
    repository: FakeIdentityRepository,
) -> None:
    owner = actor()
    repository.add_profile(owner.id)
    organization = await service.create_organization(actor=owner, name="Firm", settings={})

    with pytest.raises(HTTPException) as exc:
        await service.remove_member(
            actor=owner,
            organization_id=organization["id"],
            user_id=owner.id,
        )

    assert exc.value.status_code == 409


@pytest.mark.asyncio
async def test_member_add_update_and_removal(
    service: IdentityService,
    repository: FakeIdentityRepository,
) -> None:
    owner = actor()
    member = actor()
    repository.add_profile(owner.id)
    repository.add_profile(member.id)
    organization = await service.create_organization(actor=owner, name="Firm", settings={})

    added = await service.add_member(
        actor=owner,
        organization_id=organization["id"],
        user_id=member.id,
        role=OrganizationRole.viewer,
    )
    updated = await service.update_member(
        actor=owner,
        organization_id=organization["id"],
        user_id=member.id,
        role=OrganizationRole.lawyer,
        member_status=None,
    )
    await service.remove_member(
        actor=owner,
        organization_id=organization["id"],
        user_id=member.id,
    )

    assert added["role"] == OrganizationRole.viewer
    assert updated["role"] == OrganizationRole.lawyer
    assert await repository.get_membership(organization["id"], member.id) is None
