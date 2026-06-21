from pathlib import Path

from pglast import parse_sql

MIGRATIONS_DIR = Path(__file__).parents[2] / "database-supabase" / "supabase" / "migrations"


def test_supabase_migrations_parse() -> None:
    for migration in MIGRATIONS_DIR.glob("*.sql"):
        parse_sql(migration.read_text())


def test_phase2_migration_adds_profile_creation_and_owner_protection() -> None:
    migration = (MIGRATIONS_DIR / "20260620161744_phase2_auth_organizations_rbac.sql").read_text()

    assert "create trigger on_auth_user_created" in migration
    assert "app_private.handle_new_auth_user" in migration
    assert "prevent_final_owner_removal" in migration
    assert "organization_members_role_check" in migration
    assert "role in ('owner', 'admin', 'lawyer', 'staff', 'viewer')" in migration


def test_phase2_migration_strengthens_rls_policy_boundaries() -> None:
    migration = (MIGRATIONS_DIR / "20260620161744_phase2_auth_organizations_rbac.sql").read_text()

    assert 'drop policy if exists "organization_members_service_role_all"' in migration
    assert 'create policy "organization_members_insert_owner_admin"' in migration
    assert 'create policy "organization_members_update_owner_admin"' in migration
    assert 'create policy "profiles_update_own_permitted_fields"' in migration
    assert "app_private.is_org_member" in migration
    assert "app_private.can_manage_members" in migration


def test_phase3_migration_adds_workspace_contracts() -> None:
    migration = (
        MIGRATIONS_DIR / "20260620171540_phase3_matters_conversations_messages_audit.sql"
    ).read_text()

    assert "matters_org_reference_unique_idx" in migration
    assert "assign_message_context_and_sequence" in migration
    assert "messages_conversation_sequence_unique_idx" in migration
    assert "prevent_audit_event_mutation" in migration
    assert "prevent_client_privileged_messages" in migration


def test_phase3_migration_adds_workspace_rls_policies() -> None:
    migration = (
        MIGRATIONS_DIR / "20260620171540_phase3_matters_conversations_messages_audit.sql"
    ).read_text()

    assert 'create policy "matters_insert_owner_admin_lawyer"' in migration
    assert 'create policy "conversations_insert_matter_editors"' in migration
    assert 'create policy "messages_insert_user_messages"' in migration
    assert 'create policy "audit_events_select_owner_admin"' in migration
    assert "grant select, insert on public.messages to authenticated" in migration
