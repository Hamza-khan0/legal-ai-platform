create schema if not exists app_private;

revoke all on schema app_private from public;
grant usage on schema app_private to authenticated, service_role;

alter table public.profiles
    add column if not exists email text,
    add column if not exists full_name text,
    add column if not exists avatar_url text,
    add column if not exists status text not null default 'active';

update public.profiles
set full_name = coalesce(full_name, display_name)
where full_name is null
  and display_name is not null;

alter table public.profiles
    add constraint profiles_status_check
        check (status in ('active', 'disabled', 'deleted'));

create unique index if not exists profiles_email_lower_unique_idx
    on public.profiles (lower(email))
    where email is not null;

alter table public.organizations
    add column if not exists settings jsonb not null default '{}'::jsonb;

alter table public.organizations
    add constraint organizations_name_not_blank_check
        check (length(trim(name)) > 0),
    add constraint organizations_status_check
        check (status in ('active', 'disabled', 'deleted'));

alter table public.organization_members
    add constraint organization_members_role_check
        check (role in ('owner', 'admin', 'lawyer', 'staff', 'viewer')),
    add constraint organization_members_status_check
        check (status in ('active', 'invited', 'disabled', 'removed'));

create index if not exists organization_members_organization_role_idx
    on public.organization_members(organization_id, role)
    where status = 'active';

create index if not exists organization_members_active_user_idx
    on public.organization_members(user_id, status);

create or replace function app_private.handle_new_auth_user()
returns trigger
language plpgsql
security definer
set search_path = public, auth
as $$
begin
    insert into public.profiles (
        id,
        email,
        full_name,
        avatar_url,
        status,
        created_at,
        updated_at
    )
    values (
        new.id,
        new.email,
        nullif(new.raw_user_meta_data ->> 'full_name', ''),
        nullif(new.raw_user_meta_data ->> 'avatar_url', ''),
        'active',
        now(),
        now()
    )
    on conflict (id) do update
    set email = excluded.email,
        updated_at = now();

    return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;

create trigger on_auth_user_created
after insert on auth.users
for each row execute function app_private.handle_new_auth_user();

create or replace function app_private.sync_profile_email()
returns trigger
language plpgsql
security definer
set search_path = public, auth
as $$
begin
    update public.profiles
    set email = new.email,
        updated_at = now()
    where id = new.id;

    return new;
end;
$$;

drop trigger if exists on_auth_user_email_updated on auth.users;

create trigger on_auth_user_email_updated
after update of email on auth.users
for each row
when (old.email is distinct from new.email)
execute function app_private.sync_profile_email();

create or replace function app_private.prevent_profile_restricted_updates()
returns trigger
language plpgsql
security invoker
set search_path = public
as $$
begin
    if auth.role() <> 'service_role' then
        if new.id is distinct from old.id
            or new.email is distinct from old.email
            or new.status is distinct from old.status
            or new.created_at is distinct from old.created_at then
            raise exception 'profile restricted fields cannot be updated';
        end if;
    end if;

    return new;
end;
$$;

drop trigger if exists prevent_profile_restricted_updates on public.profiles;

create trigger prevent_profile_restricted_updates
before update on public.profiles
for each row execute function app_private.prevent_profile_restricted_updates();

create or replace function app_private.is_org_member(
    check_organization_id uuid,
    check_user_id uuid
)
returns boolean
language sql
stable
security definer
set search_path = public
as $$
    select exists (
        select 1
        from public.organization_members om
        where om.organization_id = check_organization_id
          and om.user_id = check_user_id
          and om.status = 'active'
    );
$$;

create or replace function app_private.has_org_role(
    check_organization_id uuid,
    check_user_id uuid,
    allowed_roles text[]
)
returns boolean
language sql
stable
security definer
set search_path = public
as $$
    select exists (
        select 1
        from public.organization_members om
        where om.organization_id = check_organization_id
          and om.user_id = check_user_id
          and om.status = 'active'
          and om.role = any(allowed_roles)
    );
$$;

create or replace function app_private.can_manage_members(
    check_organization_id uuid,
    check_user_id uuid
)
returns boolean
language sql
stable
security definer
set search_path = public
as $$
    select app_private.has_org_role(
        check_organization_id,
        check_user_id,
        array['owner', 'admin']
    );
$$;

create or replace function app_private.can_manage_organization(
    check_organization_id uuid,
    check_user_id uuid
)
returns boolean
language sql
stable
security definer
set search_path = public
as $$
    select app_private.has_org_role(
        check_organization_id,
        check_user_id,
        array['owner', 'admin']
    );
$$;

create or replace function app_private.can_access_matter(
    check_matter_id uuid,
    check_user_id uuid
)
returns boolean
language sql
stable
security definer
set search_path = public
as $$
    select exists (
        select 1
        from public.matters m
        where m.id = check_matter_id
          and app_private.is_org_member(m.organization_id, check_user_id)
    );
$$;

create or replace function app_private.prevent_final_owner_removal()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
declare
    active_owner_count integer;
    organization_to_check uuid;
    removing_owner boolean;
begin
    organization_to_check := coalesce(old.organization_id, new.organization_id);
    removing_owner := false;

    if tg_op = 'DELETE' then
        removing_owner := old.role = 'owner' and old.status = 'active';
    elsif tg_op = 'UPDATE' then
        removing_owner := old.role = 'owner'
            and old.status = 'active'
            and (new.role <> 'owner' or new.status <> 'active');
    end if;

    if removing_owner then
        select count(*)
        into active_owner_count
        from public.organization_members om
        where om.organization_id = organization_to_check
          and om.role = 'owner'
          and om.status = 'active'
          and om.id <> old.id;

        if active_owner_count = 0 then
            raise exception 'organization must retain at least one active owner';
        end if;
    end if;

    if tg_op = 'DELETE' then
        return old;
    end if;
    return new;
end;
$$;

drop trigger if exists prevent_final_owner_removal on public.organization_members;

create trigger prevent_final_owner_removal
before update or delete on public.organization_members
for each row execute function app_private.prevent_final_owner_removal();

drop policy if exists "profiles_select_own_or_service_role" on public.profiles;
drop policy if exists "profiles_service_role_all" on public.profiles;

create policy "profiles_select_own"
on public.profiles for select
to authenticated
using (id = auth.uid());

create policy "profiles_update_own_permitted_fields"
on public.profiles for update
to authenticated
using (id = auth.uid())
with check (id = auth.uid());

create policy "profiles_service_role_all"
on public.profiles for all
to service_role
using (true)
with check (true);

drop policy if exists "organizations_select_members" on public.organizations;
drop policy if exists "organizations_service_role_all" on public.organizations;

create policy "organizations_select_members"
on public.organizations for select
to authenticated
using (app_private.is_org_member(id, auth.uid()));

create policy "organizations_update_owner_admin"
on public.organizations for update
to authenticated
using (app_private.can_manage_organization(id, auth.uid()))
with check (app_private.can_manage_organization(id, auth.uid()));

create policy "organizations_service_role_all"
on public.organizations for all
to service_role
using (true)
with check (true);

drop policy if exists "organization_members_select_same_org" on public.organization_members;
drop policy if exists "organization_members_service_role_all" on public.organization_members;

create policy "organization_members_select_same_org"
on public.organization_members for select
to authenticated
using (app_private.is_org_member(organization_id, auth.uid()));

create policy "organization_members_insert_owner_admin"
on public.organization_members for insert
to authenticated
with check (
    app_private.can_manage_members(organization_id, auth.uid())
    and (
        role <> 'owner'
        or app_private.has_org_role(organization_id, auth.uid(), array['owner'])
    )
);

create policy "organization_members_update_owner_admin"
on public.organization_members for update
to authenticated
using (
    app_private.can_manage_members(organization_id, auth.uid())
    and (
        role <> 'owner'
        or app_private.has_org_role(organization_id, auth.uid(), array['owner'])
    )
)
with check (
    app_private.can_manage_members(organization_id, auth.uid())
    and (
        role <> 'owner'
        or app_private.has_org_role(organization_id, auth.uid(), array['owner'])
    )
);

create policy "organization_members_delete_owner_admin"
on public.organization_members for delete
to authenticated
using (
    app_private.can_manage_members(organization_id, auth.uid())
    and (
        role <> 'owner'
        or app_private.has_org_role(organization_id, auth.uid(), array['owner'])
    )
);

create policy "organization_members_service_role_all"
on public.organization_members for all
to service_role
using (true)
with check (true);

drop policy if exists "matters_select_org_members" on public.matters;
drop policy if exists "matters_service_role_all" on public.matters;

create policy "matters_select_org_members"
on public.matters for select
to authenticated
using (app_private.is_org_member(organization_id, auth.uid()));

create policy "matters_service_role_all"
on public.matters for all
to service_role
using (true)
with check (true);

drop policy if exists "conversations_select_matter_members" on public.conversations;
drop policy if exists "messages_select_matter_members" on public.messages;
drop policy if exists "uploaded_documents_select_matter_members" on public.uploaded_documents;
drop policy if exists "document_extractions_select_matter_members" on public.document_extractions;

create policy "conversations_select_matter_members"
on public.conversations for select
to authenticated
using (app_private.can_access_matter(matter_id, auth.uid()));

create policy "messages_select_matter_members"
on public.messages for select
to authenticated
using (app_private.can_access_matter(matter_id, auth.uid()));

create policy "uploaded_documents_select_matter_members"
on public.uploaded_documents for select
to authenticated
using (app_private.can_access_matter(matter_id, auth.uid()));

create policy "document_extractions_select_matter_members"
on public.document_extractions for select
to authenticated
using (app_private.can_access_matter(matter_id, auth.uid()));

drop policy if exists "audit_events_select_org_members" on public.audit_events;
drop policy if exists "jurisdiction_connections_select_org_members" on public.jurisdiction_connections;

create policy "audit_events_select_org_members"
on public.audit_events for select
to authenticated
using (
    organization_id is not null
    and app_private.is_org_member(organization_id, auth.uid())
);

create policy "jurisdiction_connections_select_org_members"
on public.jurisdiction_connections for select
to authenticated
using (
    organization_id is not null
    and app_private.is_org_member(organization_id, auth.uid())
);

grant select, update on public.profiles to authenticated;
grant select, update on public.organizations to authenticated;
grant select, insert, update, delete on public.organization_members to authenticated;

comment on function app_private.handle_new_auth_user() is
    'Creates a profile row automatically when Supabase Auth creates a user.';

comment on function app_private.prevent_final_owner_removal() is
    'Prevents organization membership changes that would leave an organization without an active owner.';
