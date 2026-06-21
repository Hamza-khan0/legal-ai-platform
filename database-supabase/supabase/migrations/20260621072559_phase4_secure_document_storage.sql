insert into storage.buckets (id, name, public, file_size_limit)
values ('legal-documents', 'legal-documents', false, 26214400)
on conflict (id) do update
set public = false,
    file_size_limit = excluded.file_size_limit;

alter table public.uploaded_documents
    add column if not exists uploaded_by uuid references auth.users(id) on delete set null,
    add column if not exists stored_filename text,
    add column if not exists storage_path text,
    add column if not exists mime_type text,
    add column if not exists file_extension text,
    add column if not exists checksum_sha256 text,
    add column if not exists retention_mode text not null default 'matter',
    add column if not exists expires_at timestamptz,
    add column if not exists uploaded_at timestamptz,
    add column if not exists deleted_at timestamptz;

update public.uploaded_documents
set uploaded_by = coalesce(uploaded_by, created_by),
    stored_filename = coalesce(stored_filename, original_filename),
    storage_path = coalesce(storage_path, storage_key),
    mime_type = coalesce(mime_type, content_type),
    uploaded_at = coalesce(uploaded_at, created_at)
where uploaded_by is null
   or stored_filename is null
   or storage_path is null
   or mime_type is null
   or uploaded_at is null;

alter table public.uploaded_documents
    drop constraint if exists uploaded_documents_status_check,
    add constraint uploaded_documents_status_check
        check (status in (
            'pending',
            'uploading',
            'available',
            'failed',
            'quarantined',
            'deleted',
            'expired'
        )),
    drop constraint if exists uploaded_documents_retention_mode_check,
    add constraint uploaded_documents_retention_mode_check
        check (retention_mode in ('temporary', 'matter', 'organization')),
    drop constraint if exists uploaded_documents_checksum_sha256_check,
    add constraint uploaded_documents_checksum_sha256_check
        check (
            checksum_sha256 is null
            or checksum_sha256 ~ '^[a-f0-9]{64}$'
        ),
    drop constraint if exists uploaded_documents_storage_path_check,
    add constraint uploaded_documents_storage_path_check
        check (
            storage_path is null
            or (
                storage_path not like '%..%'
                and storage_path not like '/%'
                and storage_path not like '%\\%'
            )
        ),
    drop constraint if exists uploaded_documents_temporary_expiry_check,
    add constraint uploaded_documents_temporary_expiry_check
        check (
            retention_mode <> 'temporary'
            or expires_at is not null
        ),
    drop constraint if exists uploaded_documents_deleted_status_check,
    add constraint uploaded_documents_deleted_status_check
        check (
            (status in ('deleted', 'expired') and deleted_at is not null)
            or status not in ('deleted', 'expired')
        );

create index if not exists uploaded_documents_matter_status_uploaded_idx
    on public.uploaded_documents (matter_id, status, uploaded_at desc, id desc);

create index if not exists uploaded_documents_org_status_uploaded_idx
    on public.uploaded_documents (organization_id, status, uploaded_at desc, id desc);

create index if not exists uploaded_documents_expiry_cleanup_idx
    on public.uploaded_documents (expires_at)
    where status in ('available', 'failed', 'uploading')
      and expires_at is not null;

create unique index if not exists uploaded_documents_storage_object_unique_idx
    on public.uploaded_documents (storage_bucket, storage_path)
    where storage_path is not null;

create or replace function app_private.can_upload_document(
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
          and m.status <> 'archived'
          and app_private.has_org_role(
            m.organization_id,
            check_user_id,
            array['owner', 'admin', 'lawyer', 'staff']
          )
    );
$$;

create or replace function app_private.can_manage_document(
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

drop policy if exists "uploaded_documents_select_matter_members" on public.uploaded_documents;
drop policy if exists "uploaded_documents_insert_matter_uploaders" on public.uploaded_documents;
drop policy if exists "uploaded_documents_update_document_managers" on public.uploaded_documents;
drop policy if exists "uploaded_documents_service_role_all" on public.uploaded_documents;

create policy "uploaded_documents_select_matter_members"
on public.uploaded_documents for select
to authenticated
using (
    status not in ('deleted', 'expired')
    and app_private.can_access_matter(matter_id, auth.uid())
);

create policy "uploaded_documents_insert_matter_uploaders"
on public.uploaded_documents for insert
to authenticated
with check (
    uploaded_by = auth.uid()
    and created_by = auth.uid()
    and app_private.can_upload_document(matter_id, auth.uid())
);

create policy "uploaded_documents_update_document_managers"
on public.uploaded_documents for update
to authenticated
using (
    status not in ('deleted', 'expired')
    and app_private.can_manage_document(matter_id, auth.uid())
)
with check (
    app_private.can_manage_document(matter_id, auth.uid())
);

create policy "uploaded_documents_service_role_all"
on public.uploaded_documents for all
to service_role
using (true)
with check (true);

drop policy if exists "storage_legal_documents_service_role_all" on storage.objects;
drop policy if exists "storage_legal_documents_no_authenticated_writes" on storage.objects;

create policy "storage_legal_documents_service_role_all"
on storage.objects for all
to service_role
using (bucket_id = 'legal-documents')
with check (bucket_id = 'legal-documents');

grant select, insert, update on public.uploaded_documents to authenticated;

comment on table public.uploaded_documents is
    'Private original client files stored in Supabase Storage. Browser clients must use backend-mediated document APIs, not direct public object URLs.';

comment on policy "storage_legal_documents_service_role_all" on storage.objects is
    'The backend service role manages private legal document objects after application authorization checks.';
