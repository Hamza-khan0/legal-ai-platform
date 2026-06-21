# Supabase Schema

The schema creates foundational relational records for profiles, organizations, organization
members, matters, conversations, uploaded documents, extracted text, audit events, and jurisdiction
connection configuration.

Phase 2 extends the identity foundation with profile email/status fields, organization settings,
strict organization roles, profile synchronization triggers from Supabase Auth, and final-owner
protection for organization membership changes.

Phase 3 completes the workspace foundation:

- matters have organization-scoped reference uniqueness, jurisdiction/type fields, recoverable
  archive/closed states, and indexed filters;
- conversations inherit matter access and track `last_message_at`;
- messages have validated roles/content types, non-null stable `sequence_number`, optional parent
  links, and idempotency keys;
- audit events include action/resource/request context and are append-only for normal users.

Vector embeddings are intentionally excluded from Supabase. Pinecone is the vector database.

Matter-scoped tables carry both `organization_id` and `matter_id` for query ergonomics, with
composite foreign keys enforcing that conversations, messages, uploaded documents, and document
extractions cannot point across organization boundaries.
