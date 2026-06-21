alter table public.matters
    add column if not exists reference_number text,
    add column if not exists description text,
    add column if not exists jurisdiction_code text,
    add column if not exists subjurisdiction_code text,
    add column if not exists matter_type text,
    add column if not exists client_name text,
    add column if not exists opened_at timestamptz not null default now(),
    add column if not exists closed_at timestamptz;

alter table public.matters
    drop constraint if exists matters_status_check,
    add constraint matters_status_check
        check (status in ('open', 'pending', 'closed', 'archived')),
    drop constraint if exists matters_title_not_blank_check,
    add constraint matters_title_not_blank_check
        check (length(trim(title)) > 0),
    drop constraint if exists matters_reference_not_blank_check,
    add constraint matters_reference_not_blank_check
        check (reference_number is null or length(trim(reference_number)) > 0),
    drop constraint if exists matters_closed_at_status_check,
    add constraint matters_closed_at_status_check
        check (
            (status in ('closed', 'archived') and closed_at is not null)
            or (status in ('open', 'pending') and closed_at is null)
        );

create unique index if not exists matters_org_reference_unique_idx
    on public.matters (organization_id, lower(reference_number))
    where reference_number is not null and status <> 'archived';

create index if not exists matters_org_status_created_idx
    on public.matters (organization_id, status, created_at desc);

create index if not exists matters_org_jurisdiction_idx
    on public.matters (organization_id, jurisdiction_code);

create index if not exists matters_org_type_idx
    on public.matters (organization_id, matter_type);

alter table public.conversations
    add column if not exists last_message_at timestamptz;

alter table public.conversations
    drop constraint if exists conversations_status_check,
    add constraint conversations_status_check
        check (status in ('active', 'archived')),
    drop constraint if exists conversations_title_not_blank_check,
    add constraint conversations_title_not_blank_check
        check (title is null or length(trim(title)) > 0);

create index if not exists conversations_matter_status_updated_idx
    on public.conversations (matter_id, status, updated_at desc);

alter table public.messages
    add column if not exists content_type text not null default 'text',
    add column if not exists sequence_number bigint,
    add column if not exists parent_message_id uuid,
    add column if not exists idempotency_key text;

with numbered_messages as (
    select id,
           row_number() over (
               partition by conversation_id
               order by created_at asc, id asc
           ) as generated_sequence
    from public.messages
    where sequence_number is null
)
update public.messages msg
set sequence_number = numbered_messages.generated_sequence
from numbered_messages
where msg.id = numbered_messages.id;

alter table public.messages
    drop constraint if exists messages_role_check,
    add constraint messages_role_check
        check (role in ('user', 'assistant', 'system', 'tool')),
    drop constraint if exists messages_content_type_check,
    add constraint messages_content_type_check
        check (content_type in ('text', 'structured', 'error')),
    drop constraint if exists messages_status_check,
    add constraint messages_status_check
        check (status in ('active', 'archived', 'deleted')),
    drop constraint if exists messages_content_not_blank_check,
    add constraint messages_content_not_blank_check
        check (length(trim(content)) > 0);

alter table public.messages
    alter column sequence_number set not null;

alter table public.messages
    drop constraint if exists messages_parent_message_id_fkey,
    add constraint messages_parent_message_id_fkey
        foreign key (parent_message_id)
        references public.messages(id)
        on delete set null;

create unique index if not exists messages_conversation_sequence_unique_idx
    on public.messages (conversation_id, sequence_number);

create unique index if not exists messages_conversation_idempotency_unique_idx
    on public.messages (conversation_id, idempotency_key)
    where idempotency_key is not null;

create index if not exists messages_conversation_sequence_idx
    on public.messages (conversation_id, sequence_number asc, created_at asc);

alter table public.audit_events
    add column if not exists action text,
    add column if not exists resource_type text,
    add column if not exists resource_id uuid,
    add column if not exists request_id text,
    add column if not exists ip_address inet,
    add column if not exists user_agent text,
    add column if not exists occurred_at timestamptz not null default now();

update public.audit_events
set action = coalesce(action, event_type),
    resource_type = coalesce(resource_type, 'legacy'),
    occurred_at = coalesce(occurred_at, created_at)
where action is null
   or resource_type is null;

alter table public.audit_events
    alter column action set not null,
    alter column resource_type set not null,
    drop constraint if exists audit_events_action_not_blank_check,
    add constraint audit_events_action_not_blank_check
        check (length(trim(action)) > 0),
    drop constraint if exists audit_events_resource_type_not_blank_check,
    add constraint audit_events_resource_type_not_blank_check
        check (length(trim(resource_type)) > 0);

create index if not exists audit_events_org_occurred_idx
    on public.audit_events (organization_id, occurred_at desc, id desc);

create index if not exists audit_events_matter_occurred_idx
    on public.audit_events (matter_id, occurred_at desc, id desc);

create or replace function app_private.can_create_matter(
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
        array['owner', 'admin', 'lawyer']
    );
$$;

create or replace function app_private.can_update_matter(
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
          and app_private.has_org_role(
            m.organization_id,
            check_user_id,
            array['owner', 'admin', 'lawyer', 'staff']
          )
    );
$$;

create or replace function app_private.can_archive_matter(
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
          and app_private.has_org_role(
            m.organization_id,
            check_user_id,
            array['owner', 'admin']
          )
    );
$$;

create or replace function app_private.can_read_audit_events(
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

create or replace function app_private.can_read_matter_audit_events(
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
          and app_private.has_org_role(
            m.organization_id,
            check_user_id,
            array['owner', 'admin', 'lawyer']
          )
    );
$$;

create or replace function app_private.set_conversation_organization()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
begin
    select m.organization_id
    into new.organization_id
    from public.matters m
    where m.id = new.matter_id;

    if new.organization_id is null then
        raise exception 'conversation matter does not exist';
    end if;

    return new;
end;
$$;

drop trigger if exists set_conversation_organization on public.conversations;

create trigger set_conversation_organization
before insert or update of matter_id on public.conversations
for each row execute function app_private.set_conversation_organization();

create or replace function app_private.assign_message_context_and_sequence()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
declare
    next_sequence bigint;
begin
    perform 1
    from public.conversations c
    where c.id = new.conversation_id
    for update;

    select c.matter_id, c.organization_id
    into new.matter_id, new.organization_id
    from public.conversations c
    where c.id = new.conversation_id;

    if new.matter_id is null or new.organization_id is null then
        raise exception 'message conversation does not exist';
    end if;

    if new.sequence_number is null then
        select coalesce(max(m.sequence_number), 0) + 1
        into next_sequence
        from public.messages m
        where m.conversation_id = new.conversation_id;

        new.sequence_number := next_sequence;
    end if;

    return new;
end;
$$;

drop trigger if exists assign_message_context_and_sequence on public.messages;

create trigger assign_message_context_and_sequence
before insert on public.messages
for each row execute function app_private.assign_message_context_and_sequence();

create or replace function app_private.touch_conversation_after_message()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
begin
    update public.conversations
    set last_message_at = new.created_at,
        updated_at = now()
    where id = new.conversation_id;

    return new;
end;
$$;

drop trigger if exists touch_conversation_after_message on public.messages;

create trigger touch_conversation_after_message
after insert on public.messages
for each row execute function app_private.touch_conversation_after_message();

create or replace function app_private.prevent_audit_event_mutation()
returns trigger
language plpgsql
security invoker
set search_path = public
as $$
begin
    if auth.role() <> 'service_role' then
        raise exception 'audit events are append-only';
    end if;

    if tg_op = 'DELETE' then
        return old;
    end if;
    return new;
end;
$$;

drop trigger if exists prevent_audit_event_update on public.audit_events;
drop trigger if exists prevent_audit_event_delete on public.audit_events;

create trigger prevent_audit_event_update
before update on public.audit_events
for each row execute function app_private.prevent_audit_event_mutation();

create trigger prevent_audit_event_delete
before delete on public.audit_events
for each row execute function app_private.prevent_audit_event_mutation();

create or replace function app_private.prevent_client_privileged_messages()
returns trigger
language plpgsql
security invoker
set search_path = public
as $$
begin
    if auth.role() <> 'service_role' and new.role in ('system', 'tool') then
        raise exception 'system and tool messages require privileged backend logic';
    end if;

    return new;
end;
$$;

drop trigger if exists prevent_client_privileged_messages on public.messages;

create trigger prevent_client_privileged_messages
before insert on public.messages
for each row execute function app_private.prevent_client_privileged_messages();

drop policy if exists "matters_select_org_members" on public.matters;
drop policy if exists "matters_insert_owner_admin_lawyer" on public.matters;
drop policy if exists "matters_update_owner_admin_lawyer_staff" on public.matters;
drop policy if exists "matters_service_role_all" on public.matters;

create policy "matters_select_org_members"
on public.matters for select
to authenticated
using (app_private.is_org_member(organization_id, auth.uid()));

create policy "matters_insert_owner_admin_lawyer"
on public.matters for insert
to authenticated
with check (
    created_by = auth.uid()
    and app_private.can_create_matter(organization_id, auth.uid())
);

create policy "matters_update_owner_admin_lawyer_staff"
on public.matters for update
to authenticated
using (app_private.can_update_matter(id, auth.uid()))
with check (app_private.can_update_matter(id, auth.uid()));

create policy "matters_service_role_all"
on public.matters for all
to service_role
using (true)
with check (true);

drop policy if exists "conversations_select_matter_members" on public.conversations;
drop policy if exists "conversations_insert_matter_editors" on public.conversations;
drop policy if exists "conversations_update_matter_editors" on public.conversations;
drop policy if exists "conversations_service_role_all" on public.conversations;

create policy "conversations_select_matter_members"
on public.conversations for select
to authenticated
using (app_private.can_access_matter(matter_id, auth.uid()));

create policy "conversations_insert_matter_editors"
on public.conversations for insert
to authenticated
with check (
    created_by = auth.uid()
    and app_private.can_update_matter(matter_id, auth.uid())
);

create policy "conversations_update_matter_editors"
on public.conversations for update
to authenticated
using (app_private.can_update_matter(matter_id, auth.uid()))
with check (app_private.can_update_matter(matter_id, auth.uid()));

create policy "conversations_service_role_all"
on public.conversations for all
to service_role
using (true)
with check (true);

drop policy if exists "messages_select_matter_members" on public.messages;
drop policy if exists "messages_insert_user_messages" on public.messages;
drop policy if exists "messages_service_role_all" on public.messages;

create policy "messages_select_matter_members"
on public.messages for select
to authenticated
using (app_private.can_access_matter(matter_id, auth.uid()));

create policy "messages_insert_user_messages"
on public.messages for insert
to authenticated
with check (
    created_by = auth.uid()
    and role = 'user'
    and app_private.can_update_matter(matter_id, auth.uid())
);

create policy "messages_service_role_all"
on public.messages for all
to service_role
using (true)
with check (true);

drop policy if exists "audit_events_select_org_members" on public.audit_events;
drop policy if exists "audit_events_select_owner_admin" on public.audit_events;
drop policy if exists "audit_events_service_role_all" on public.audit_events;

create policy "audit_events_select_owner_admin"
on public.audit_events for select
to authenticated
using (
    (
        organization_id is not null
        and app_private.can_read_audit_events(organization_id, auth.uid())
    )
    or (
        matter_id is not null
        and app_private.can_read_matter_audit_events(matter_id, auth.uid())
    )
);

create policy "audit_events_service_role_all"
on public.audit_events for all
to service_role
using (true)
with check (true);

grant select, insert, update on public.matters to authenticated;
grant select, insert, update on public.conversations to authenticated;
grant select, insert on public.messages to authenticated;
grant select on public.audit_events to authenticated;

comment on table public.matters is
    'Client matter container. Access inherits from active organization membership; delete operations should archive by default.';

comment on table public.conversations is
    'Conversation records for legal work. Access inherits from the parent matter.';

comment on table public.messages is
    'Ordered conversation messages. The Phase 3 backend stores user messages only and does not generate AI responses.';

comment on table public.audit_events is
    'Append-only security and operational audit trail. Normal application users may read only authorized tenant-scoped history.';
