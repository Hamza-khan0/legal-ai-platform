from uuid import UUID, uuid4

import pytest
from fastapi import HTTPException

from app.auth.models import AuthenticatedUser
from app.auth.permissions import OrganizationRole
from app.schemas.workspace import (
    ConversationCreateRequest,
    MatterCreateRequest,
    MatterFilters,
    MatterUpdateRequest,
    MessageCreateRequest,
)
from app.services.identity import IdentityService
from app.services.workspace import AuditContext, WorkspaceService
from tests.fakes import FakeIdentityRepository, FakeWorkspaceRepository


@pytest.fixture
def identity_repository() -> FakeIdentityRepository:
    return FakeIdentityRepository()


@pytest.fixture
def workspace_repository(identity_repository: FakeIdentityRepository) -> FakeWorkspaceRepository:
    return FakeWorkspaceRepository(identity_repository)


@pytest.fixture
def service(
    identity_repository: FakeIdentityRepository,
    workspace_repository: FakeWorkspaceRepository,
) -> WorkspaceService:
    return WorkspaceService(
        repository=workspace_repository,
        identity=IdentityService(identity_repository),
    )


def actor(user_id: UUID | None = None) -> AuthenticatedUser:
    return AuthenticatedUser(id=user_id or uuid4(), email="user@example.com")


async def create_org_with_role(
    identity_repository: FakeIdentityRepository,
    role: OrganizationRole,
) -> tuple[AuthenticatedUser, AuthenticatedUser, UUID]:
    owner = actor()
    member = actor()
    identity_repository.add_profile(owner.id)
    identity_repository.add_profile(member.id)
    identity = IdentityService(identity_repository)
    organization = await identity.create_organization(actor=owner, name="Firm", settings={})
    if role != OrganizationRole.owner:
        await identity.add_member(
            actor=owner,
            organization_id=organization["id"],
            user_id=member.id,
            role=role,
        )
    return owner, member if role != OrganizationRole.owner else owner, organization["id"]


@pytest.mark.asyncio
async def test_lawyer_can_create_update_archive_and_audit_matter(
    service: WorkspaceService,
    identity_repository: FakeIdentityRepository,
    workspace_repository: FakeWorkspaceRepository,
) -> None:
    _, lawyer, organization_id = await create_org_with_role(
        identity_repository,
        OrganizationRole.lawyer,
    )

    matter = await service.create_matter(
        actor=lawyer,
        payload=MatterCreateRequest(
            organization_id=organization_id,
            title="Commercial dispute",
            reference_number="M-001",
            jurisdiction_code="pk",
            matter_type="civil",
            client_name="Client",
        ),
        audit=AuditContext(request_id="req-1"),
    )
    updated = await service.update_matter(
        actor=lawyer,
        matter_id=matter["id"],
        payload=MatterUpdateRequest(description="Updated facts"),
        audit=AuditContext(request_id="req-2"),
    )

    with pytest.raises(HTTPException) as archive_exc:
        await service.archive_matter(
            actor=lawyer,
            matter_id=matter["id"],
            audit=AuditContext(request_id="req-3"),
        )

    assert updated["description"] == "Updated facts"
    assert archive_exc.value.status_code == 403
    assert [event["action"] for event in workspace_repository.audit_events] == [
        "matter.created",
        "matter.updated",
        "authorization.failure",
    ]


@pytest.mark.asyncio
async def test_owner_archive_is_soft_delete(
    service: WorkspaceService,
    identity_repository: FakeIdentityRepository,
) -> None:
    owner, _, organization_id = await create_org_with_role(
        identity_repository, OrganizationRole.owner
    )
    matter = await service.create_matter(
        actor=owner,
        payload=MatterCreateRequest(organization_id=organization_id, title="Matter"),
        audit=AuditContext(),
    )

    archived = await service.archive_matter(
        actor=owner,
        matter_id=matter["id"],
        audit=AuditContext(),
    )

    assert archived["status"] == "archived"
    assert archived["closed_at"] is not None


@pytest.mark.asyncio
async def test_viewer_has_read_only_matter_access(
    service: WorkspaceService,
    identity_repository: FakeIdentityRepository,
) -> None:
    owner, viewer, organization_id = await create_org_with_role(
        identity_repository,
        OrganizationRole.viewer,
    )
    matter = await service.create_matter(
        actor=owner,
        payload=MatterCreateRequest(organization_id=organization_id, title="Matter"),
        audit=AuditContext(),
    )

    read = await service.get_matter(actor=viewer, matter_id=matter["id"])
    with pytest.raises(HTTPException) as exc:
        await service.update_matter(
            actor=viewer,
            matter_id=matter["id"],
            payload=MatterUpdateRequest(description="Nope"),
            audit=AuditContext(),
        )

    assert read["id"] == matter["id"]
    assert exc.value.status_code == 403


@pytest.mark.asyncio
async def test_staff_can_update_only_operational_matter_fields(
    service: WorkspaceService,
    identity_repository: FakeIdentityRepository,
) -> None:
    owner, staff, organization_id = await create_org_with_role(
        identity_repository,
        OrganizationRole.staff,
    )
    matter = await service.create_matter(
        actor=owner,
        payload=MatterCreateRequest(organization_id=organization_id, title="Matter"),
        audit=AuditContext(),
    )

    changed = await service.update_matter(
        actor=staff,
        matter_id=matter["id"],
        payload=MatterUpdateRequest(status="pending"),
        audit=AuditContext(),
    )
    with pytest.raises(HTTPException) as exc:
        await service.update_matter(
            actor=staff,
            matter_id=matter["id"],
            payload=MatterUpdateRequest(title="Restricted"),
            audit=AuditContext(),
        )

    assert changed["status"] == "pending"
    assert exc.value.status_code == 403


@pytest.mark.asyncio
async def test_cross_organization_matter_access_is_not_found(
    service: WorkspaceService,
    identity_repository: FakeIdentityRepository,
) -> None:
    owner, _, organization_id = await create_org_with_role(
        identity_repository,
        OrganizationRole.owner,
    )
    outsider = actor()
    identity_repository.add_profile(outsider.id)
    matter = await service.create_matter(
        actor=owner,
        payload=MatterCreateRequest(organization_id=organization_id, title="Matter"),
        audit=AuditContext(),
    )

    with pytest.raises(HTTPException) as exc:
        await service.get_matter(actor=outsider, matter_id=matter["id"])

    assert exc.value.status_code == 404


@pytest.mark.asyncio
async def test_duplicate_reference_is_rejected(
    service: WorkspaceService,
    identity_repository: FakeIdentityRepository,
) -> None:
    owner, _, organization_id = await create_org_with_role(
        identity_repository,
        OrganizationRole.owner,
    )
    payload = MatterCreateRequest(
        organization_id=organization_id,
        title="Matter",
        reference_number="REF-1",
    )
    await service.create_matter(actor=owner, payload=payload, audit=AuditContext())

    with pytest.raises(HTTPException) as exc:
        await service.create_matter(actor=owner, payload=payload, audit=AuditContext())

    assert exc.value.status_code == 409


@pytest.mark.asyncio
async def test_conversation_access_inherits_from_matter(
    service: WorkspaceService,
    identity_repository: FakeIdentityRepository,
) -> None:
    owner, lawyer, organization_id = await create_org_with_role(
        identity_repository,
        OrganizationRole.lawyer,
    )
    matter = await service.create_matter(
        actor=owner,
        payload=MatterCreateRequest(organization_id=organization_id, title="Matter"),
        audit=AuditContext(),
    )

    conversation = await service.create_conversation(
        actor=lawyer,
        matter_id=matter["id"],
        payload=ConversationCreateRequest(title="Intake"),
        audit=AuditContext(),
    )

    assert conversation["matter_id"] == matter["id"]
    assert conversation["organization_id"] == organization_id


@pytest.mark.asyncio
async def test_message_ordering_pagination_and_audit(
    service: WorkspaceService,
    identity_repository: FakeIdentityRepository,
    workspace_repository: FakeWorkspaceRepository,
) -> None:
    owner, lawyer, organization_id = await create_org_with_role(
        identity_repository,
        OrganizationRole.lawyer,
    )
    matter = await service.create_matter(
        actor=owner,
        payload=MatterCreateRequest(organization_id=organization_id, title="Matter"),
        audit=AuditContext(),
    )
    conversation = await service.create_conversation(
        actor=lawyer,
        matter_id=matter["id"],
        payload=ConversationCreateRequest(title="Intake"),
        audit=AuditContext(),
    )
    for index in range(3):
        await service.create_user_message(
            actor=lawyer,
            conversation_id=conversation["id"],
            payload=MessageCreateRequest(content=f"Message {index + 1}"),
            audit=AuditContext(),
        )

    page = await service.list_messages(
        actor=lawyer,
        conversation_id=conversation["id"],
        limit=2,
        offset=1,
    )

    assert [message["sequence_number"] for message in page] == [2, 3]
    assert [event["action"] for event in workspace_repository.audit_events].count(
        "message.created"
    ) == 3


@pytest.mark.asyncio
async def test_viewer_cannot_create_user_message(
    service: WorkspaceService,
    identity_repository: FakeIdentityRepository,
) -> None:
    owner, viewer, organization_id = await create_org_with_role(
        identity_repository,
        OrganizationRole.viewer,
    )
    matter = await service.create_matter(
        actor=owner,
        payload=MatterCreateRequest(organization_id=organization_id, title="Matter"),
        audit=AuditContext(),
    )
    conversation = await service.create_conversation(
        actor=owner,
        matter_id=matter["id"],
        payload=ConversationCreateRequest(title="Intake"),
        audit=AuditContext(),
    )

    with pytest.raises(HTTPException) as exc:
        await service.create_user_message(
            actor=viewer,
            conversation_id=conversation["id"],
            payload=MessageCreateRequest(content="I should not write"),
            audit=AuditContext(),
        )

    assert exc.value.status_code == 403


@pytest.mark.asyncio
async def test_audit_access_rules(
    service: WorkspaceService,
    identity_repository: FakeIdentityRepository,
) -> None:
    owner, lawyer, organization_id = await create_org_with_role(
        identity_repository,
        OrganizationRole.lawyer,
    )
    viewer = actor()
    identity_repository.add_profile(viewer.id)
    await IdentityService(identity_repository).add_member(
        actor=owner,
        organization_id=organization_id,
        user_id=viewer.id,
        role=OrganizationRole.viewer,
    )
    matter = await service.create_matter(
        actor=owner,
        payload=MatterCreateRequest(organization_id=organization_id, title="Matter"),
        audit=AuditContext(),
    )

    org_events = await service.list_organization_audit_events(
        actor=owner,
        organization_id=organization_id,
        limit=10,
        offset=0,
        audit=AuditContext(),
    )
    matter_events = await service.list_matter_audit_events(
        actor=lawyer,
        matter_id=matter["id"],
        limit=10,
        offset=0,
        audit=AuditContext(),
    )
    with pytest.raises(HTTPException) as exc:
        await service.list_matter_audit_events(
            actor=viewer,
            matter_id=matter["id"],
            limit=10,
            offset=0,
            audit=AuditContext(),
        )

    assert org_events
    assert matter_events
    assert exc.value.status_code == 403


def test_message_create_request_rejects_privileged_role() -> None:
    with pytest.raises(ValueError):
        MessageCreateRequest.model_validate({"content": "hello", "role": "system"})


@pytest.mark.asyncio
async def test_matter_filtering(
    service: WorkspaceService,
    identity_repository: FakeIdentityRepository,
) -> None:
    owner, _, organization_id = await create_org_with_role(
        identity_repository,
        OrganizationRole.owner,
    )
    await service.create_matter(
        actor=owner,
        payload=MatterCreateRequest(
            organization_id=organization_id,
            title="Tax advisory",
            jurisdiction_code="pk",
            matter_type="tax",
        ),
        audit=AuditContext(),
    )
    await service.create_matter(
        actor=owner,
        payload=MatterCreateRequest(
            organization_id=organization_id,
            title="Civil dispute",
            jurisdiction_code="pk",
            matter_type="civil",
        ),
        audit=AuditContext(),
    )

    matters = await service.list_matters(
        actor=owner,
        filters=MatterFilters(matter_type="tax", search="tax"),
    )

    assert len(matters) == 1
    assert matters[0]["title"] == "Tax advisory"
