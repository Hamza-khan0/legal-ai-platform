# Security Model

Row Level Security is enabled on every sensitive table.

- Organization membership is the primary access boundary.
- Supabase Auth creates users; a security-definer trigger creates the matching `profiles` row.
- Users can update only permitted profile presentation fields.
- Matters inherit organization access.
- Conversations, messages, uploaded documents, and document extractions inherit matter access.
- Matter writes are constrained by role: owner/admin full access, lawyer create/read/update, staff
  operational updates, viewer read-only.
- Clients may insert only user messages; system and tool messages are reserved for privileged
  backend logic in later phases.
- Backend service-role operations are isolated through service-role policies.
- Unauthenticated users have no policies granting access to legal matter data.
- Organization membership writes are restricted to active owners/admins, with owner role changes
  reserved for active owners.
- A trigger prevents removing or demoting the final active owner of an organization.
- Audit events are append-only for normal application users. Organization-wide audit logs are
  limited to owners/admins; matter-level audit logs are available to owners, admins, and lawyers.

Secrets and API keys must not be stored in public tables or committed to source control.
