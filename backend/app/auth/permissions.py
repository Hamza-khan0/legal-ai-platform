from enum import StrEnum


class OrganizationRole(StrEnum):
    owner = "owner"
    admin = "admin"
    lawyer = "lawyer"
    staff = "staff"
    viewer = "viewer"


class OrganizationPermission(StrEnum):
    read_organization = "read_organization"
    manage_organization = "manage_organization"
    read_members = "read_members"
    manage_members = "manage_members"
    manage_owners = "manage_owners"
    create_matter = "create_matter"
    read_matter = "read_matter"
    update_matter = "update_matter"
    archive_matter = "archive_matter"
    create_conversation = "create_conversation"
    update_conversation = "update_conversation"
    create_user_message = "create_user_message"
    read_organization_audit = "read_organization_audit"
    read_matter_audit = "read_matter_audit"
    upload_document = "upload_document"
    read_document = "read_document"
    download_document = "download_document"
    manage_document = "manage_document"
    permanently_delete_document = "permanently_delete_document"


ROLE_PERMISSIONS: dict[OrganizationRole, set[OrganizationPermission]] = {
    OrganizationRole.owner: {
        OrganizationPermission.read_organization,
        OrganizationPermission.manage_organization,
        OrganizationPermission.read_members,
        OrganizationPermission.manage_members,
        OrganizationPermission.manage_owners,
        OrganizationPermission.create_matter,
        OrganizationPermission.read_matter,
        OrganizationPermission.update_matter,
        OrganizationPermission.archive_matter,
        OrganizationPermission.create_conversation,
        OrganizationPermission.update_conversation,
        OrganizationPermission.create_user_message,
        OrganizationPermission.read_organization_audit,
        OrganizationPermission.read_matter_audit,
        OrganizationPermission.upload_document,
        OrganizationPermission.read_document,
        OrganizationPermission.download_document,
        OrganizationPermission.manage_document,
        OrganizationPermission.permanently_delete_document,
    },
    OrganizationRole.admin: {
        OrganizationPermission.read_organization,
        OrganizationPermission.manage_organization,
        OrganizationPermission.read_members,
        OrganizationPermission.manage_members,
        OrganizationPermission.create_matter,
        OrganizationPermission.read_matter,
        OrganizationPermission.update_matter,
        OrganizationPermission.archive_matter,
        OrganizationPermission.create_conversation,
        OrganizationPermission.update_conversation,
        OrganizationPermission.create_user_message,
        OrganizationPermission.read_organization_audit,
        OrganizationPermission.read_matter_audit,
        OrganizationPermission.upload_document,
        OrganizationPermission.read_document,
        OrganizationPermission.download_document,
        OrganizationPermission.manage_document,
        OrganizationPermission.permanently_delete_document,
    },
    OrganizationRole.lawyer: {
        OrganizationPermission.read_organization,
        OrganizationPermission.read_members,
        OrganizationPermission.create_matter,
        OrganizationPermission.read_matter,
        OrganizationPermission.update_matter,
        OrganizationPermission.create_conversation,
        OrganizationPermission.update_conversation,
        OrganizationPermission.create_user_message,
        OrganizationPermission.read_matter_audit,
        OrganizationPermission.upload_document,
        OrganizationPermission.read_document,
        OrganizationPermission.download_document,
        OrganizationPermission.manage_document,
    },
    OrganizationRole.staff: {
        OrganizationPermission.read_organization,
        OrganizationPermission.read_members,
        OrganizationPermission.read_matter,
        OrganizationPermission.update_matter,
        OrganizationPermission.upload_document,
        OrganizationPermission.read_document,
    },
    OrganizationRole.viewer: {
        OrganizationPermission.read_organization,
        OrganizationPermission.read_matter,
        OrganizationPermission.read_document,
        OrganizationPermission.download_document,
    },
}


def role_has_permission(role: OrganizationRole, permission: OrganizationPermission) -> bool:
    return permission in ROLE_PERMISSIONS[role]
