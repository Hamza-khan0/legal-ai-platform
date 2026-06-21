create extension if not exists "pgcrypto";

create table public.profiles (
    id uuid primary key references auth.users(id) on delete cascade,
    display_name text,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    metadata jsonb not null default '{}'::jsonb
);

comment on table public.profiles is
    'User profile records. Access is limited to the owning user and backend service role.';

create table public.organizations (
    id uuid primary key default gen_random_uuid(),
    name text not null,
    status text not null default 'active',
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    created_by uuid references auth.users(id) on delete set null,
    metadata jsonb not null default '{}'::jsonb
);

comment on table public.organizations is
    'Legal workspaces. Users may only read organizations where they are members.';

create table public.organization_members (
    id uuid primary key default gen_random_uuid(),
    organization_id uuid not null references public.organizations(id) on delete cascade,
    user_id uuid not null references auth.users(id) on delete cascade,
    role text not null,
    status text not null default 'active',
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    created_by uuid references auth.users(id) on delete set null,
    metadata jsonb not null default '{}'::jsonb,
    unique (organization_id, user_id)
);

comment on table public.organization_members is
    'Organization access boundary. Membership drives RLS for matters and legal matter data.';

create table public.matters (
    id uuid primary key default gen_random_uuid(),
    organization_id uuid not null references public.organizations(id) on delete cascade,
    title text not null,
    status text not null default 'open',
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    created_by uuid references auth.users(id) on delete set null,
    metadata jsonb not null default '{}'::jsonb,
    unique (id, organization_id)
);

comment on table public.matters is
    'Client matter container. Access inherits from organization membership.';

create table public.conversations (
    id uuid primary key default gen_random_uuid(),
    organization_id uuid not null references public.organizations(id) on delete cascade,
    matter_id uuid not null,
    title text,
    status text not null default 'active',
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    created_by uuid references auth.users(id) on delete set null,
    metadata jsonb not null default '{}'::jsonb,
    unique (id, matter_id, organization_id),
    foreign key (matter_id, organization_id)
        references public.matters(id, organization_id)
        on delete cascade
);

comment on table public.conversations is
    'Conversation records for legal work. Access inherits from the parent matter.';

create table public.messages (
    id uuid primary key default gen_random_uuid(),
    organization_id uuid not null references public.organizations(id) on delete cascade,
    matter_id uuid not null,
    conversation_id uuid not null,
    role text not null,
    content text not null,
    status text not null default 'active',
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    created_by uuid references auth.users(id) on delete set null,
    metadata jsonb not null default '{}'::jsonb,
    foreign key (matter_id, organization_id)
        references public.matters(id, organization_id)
        on delete cascade,
    foreign key (conversation_id, matter_id, organization_id)
        references public.conversations(id, matter_id, organization_id)
        on delete cascade
);

comment on table public.messages is
    'Legal chat content. Unauthenticated users must never read these records.';

create table public.uploaded_documents (
    id uuid primary key default gen_random_uuid(),
    organization_id uuid not null references public.organizations(id) on delete cascade,
    matter_id uuid not null,
    storage_bucket text not null,
    storage_key text not null,
    original_filename text not null,
    content_type text not null,
    size_bytes bigint not null check (size_bytes >= 0),
    status text not null default 'uploaded',
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    created_by uuid references auth.users(id) on delete set null,
    metadata jsonb not null default '{}'::jsonb,
    unique (id, matter_id, organization_id),
    foreign key (matter_id, organization_id)
        references public.matters(id, organization_id)
        on delete cascade
);

comment on table public.uploaded_documents is
    'Private client documents stored in Supabase Storage. Access inherits from the parent matter.';

create table public.document_extractions (
    id uuid primary key default gen_random_uuid(),
    organization_id uuid not null references public.organizations(id) on delete cascade,
    matter_id uuid not null,
    uploaded_document_id uuid not null,
    extracted_text text,
    status text not null default 'pending',
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    created_by uuid references auth.users(id) on delete set null,
    metadata jsonb not null default '{}'::jsonb,
    foreign key (matter_id, organization_id)
        references public.matters(id, organization_id)
        on delete cascade,
    foreign key (uploaded_document_id, matter_id, organization_id)
        references public.uploaded_documents(id, matter_id, organization_id)
        on delete cascade
);

comment on table public.document_extractions is
    'Derived private document text. RLS follows the uploaded document matter.';

create table public.audit_events (
    id uuid primary key default gen_random_uuid(),
    organization_id uuid references public.organizations(id) on delete cascade,
    matter_id uuid references public.matters(id) on delete set null,
    actor_user_id uuid references auth.users(id) on delete set null,
    event_type text not null,
    status text not null default 'recorded',
    created_at timestamptz not null default now(),
    created_by uuid references auth.users(id) on delete set null,
    metadata jsonb not null default '{}'::jsonb,
    check (matter_id is null or organization_id is not null),
    foreign key (matter_id, organization_id)
        references public.matters(id, organization_id)
        on delete set null
);

comment on table public.audit_events is
    'Security and operational audit trail. Writes are reserved for backend service-role operations.';

create table public.jurisdiction_connections (
    id uuid primary key default gen_random_uuid(),
    organization_id uuid references public.organizations(id) on delete cascade,
    jurisdiction_code text not null,
    status text not null default 'active',
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    created_by uuid references auth.users(id) on delete set null,
    metadata jsonb not null default '{}'::jsonb,
    unique (organization_id, jurisdiction_code)
);

comment on table public.jurisdiction_connections is
    'Configuration records for jurisdiction knowledge-base integrations. Secrets are not stored here.';

create index organization_members_user_id_idx on public.organization_members(user_id);
create index matters_organization_id_idx on public.matters(organization_id);
create index conversations_matter_id_idx on public.conversations(matter_id);
create index messages_conversation_id_idx on public.messages(conversation_id);
create index uploaded_documents_matter_id_idx on public.uploaded_documents(matter_id);
create index document_extractions_document_id_idx on public.document_extractions(uploaded_document_id);
create index audit_events_organization_id_idx on public.audit_events(organization_id);
create index jurisdiction_connections_organization_id_idx on public.jurisdiction_connections(organization_id);

create or replace function public.set_updated_at()
returns trigger
language plpgsql
as $$
begin
    new.updated_at = now();
    return new;
end;
$$;

create or replace function public.is_org_member(check_organization_id uuid, check_user_id uuid)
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

create or replace function public.can_access_matter(check_matter_id uuid, check_user_id uuid)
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
          and public.is_org_member(m.organization_id, check_user_id)
    );
$$;

create trigger set_profiles_updated_at
before update on public.profiles
for each row execute function public.set_updated_at();

create trigger set_organizations_updated_at
before update on public.organizations
for each row execute function public.set_updated_at();

create trigger set_organization_members_updated_at
before update on public.organization_members
for each row execute function public.set_updated_at();

create trigger set_matters_updated_at
before update on public.matters
for each row execute function public.set_updated_at();

create trigger set_conversations_updated_at
before update on public.conversations
for each row execute function public.set_updated_at();

create trigger set_messages_updated_at
before update on public.messages
for each row execute function public.set_updated_at();

create trigger set_uploaded_documents_updated_at
before update on public.uploaded_documents
for each row execute function public.set_updated_at();

create trigger set_document_extractions_updated_at
before update on public.document_extractions
for each row execute function public.set_updated_at();

create trigger set_jurisdiction_connections_updated_at
before update on public.jurisdiction_connections
for each row execute function public.set_updated_at();

alter table public.profiles enable row level security;
alter table public.organizations enable row level security;
alter table public.organization_members enable row level security;
alter table public.matters enable row level security;
alter table public.conversations enable row level security;
alter table public.messages enable row level security;
alter table public.uploaded_documents enable row level security;
alter table public.document_extractions enable row level security;
alter table public.audit_events enable row level security;
alter table public.jurisdiction_connections enable row level security;

create policy "profiles_select_own_or_service_role"
on public.profiles for select
to authenticated
using (id = auth.uid() or auth.role() = 'service_role');

create policy "profiles_service_role_all"
on public.profiles for all
to service_role
using (true)
with check (true);

create policy "organizations_select_members"
on public.organizations for select
to authenticated
using (public.is_org_member(id, auth.uid()) or auth.role() = 'service_role');

create policy "organizations_service_role_all"
on public.organizations for all
to service_role
using (true)
with check (true);

create policy "organization_members_select_same_org"
on public.organization_members for select
to authenticated
using (public.is_org_member(organization_id, auth.uid()) or auth.role() = 'service_role');

create policy "organization_members_service_role_all"
on public.organization_members for all
to service_role
using (true)
with check (true);

create policy "matters_select_org_members"
on public.matters for select
to authenticated
using (public.is_org_member(organization_id, auth.uid()) or auth.role() = 'service_role');

create policy "matters_service_role_all"
on public.matters for all
to service_role
using (true)
with check (true);

create policy "conversations_select_matter_members"
on public.conversations for select
to authenticated
using (public.can_access_matter(matter_id, auth.uid()) or auth.role() = 'service_role');

create policy "conversations_service_role_all"
on public.conversations for all
to service_role
using (true)
with check (true);

create policy "messages_select_matter_members"
on public.messages for select
to authenticated
using (public.can_access_matter(matter_id, auth.uid()) or auth.role() = 'service_role');

create policy "messages_service_role_all"
on public.messages for all
to service_role
using (true)
with check (true);

create policy "uploaded_documents_select_matter_members"
on public.uploaded_documents for select
to authenticated
using (public.can_access_matter(matter_id, auth.uid()) or auth.role() = 'service_role');

create policy "uploaded_documents_service_role_all"
on public.uploaded_documents for all
to service_role
using (true)
with check (true);

create policy "document_extractions_select_matter_members"
on public.document_extractions for select
to authenticated
using (public.can_access_matter(matter_id, auth.uid()) or auth.role() = 'service_role');

create policy "document_extractions_service_role_all"
on public.document_extractions for all
to service_role
using (true)
with check (true);

create policy "audit_events_select_org_members"
on public.audit_events for select
to authenticated
using (
    (
        organization_id is not null
        and public.is_org_member(organization_id, auth.uid())
    )
    or auth.role() = 'service_role'
);

create policy "audit_events_service_role_all"
on public.audit_events for all
to service_role
using (true)
with check (true);

create policy "jurisdiction_connections_select_org_members"
on public.jurisdiction_connections for select
to authenticated
using (
    (
        organization_id is not null
        and public.is_org_member(organization_id, auth.uid())
    )
    or auth.role() = 'service_role'
);

create policy "jurisdiction_connections_service_role_all"
on public.jurisdiction_connections for all
to service_role
using (true)
with check (true);
