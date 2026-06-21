with expected_tables(table_name) as (
    values
        ('profiles'),
        ('organizations'),
        ('organization_members'),
        ('matters'),
        ('conversations'),
        ('messages'),
        ('uploaded_documents'),
        ('document_extractions'),
        ('audit_events'),
        ('jurisdiction_connections')
)
select et.table_name
from expected_tables et
left join information_schema.tables t
    on t.table_schema = 'public'
   and t.table_name = et.table_name
where t.table_name is null;

select relname as table_without_rls
from pg_class c
join pg_namespace n on n.oid = c.relnamespace
where n.nspname = 'public'
  and c.relkind = 'r'
  and c.relname in (
      'profiles',
      'organizations',
      'organization_members',
      'matters',
      'conversations',
      'messages',
      'uploaded_documents',
      'document_extractions',
      'audit_events',
      'jurisdiction_connections'
  )
  and not c.relrowsecurity;

select tablename, policyname
from pg_policies
where schemaname = 'public'
order by tablename, policyname;

