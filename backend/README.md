# Backend

FastAPI backend for the country-agnostic Legal AI Platform.

## Development

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
uvicorn app.main:app --reload
```

The app starts without external credentials. `/api/v1/health/ready` reports missing
integration configuration as `not_configured` without exposing secrets.

## Authentication And RBAC

Protected endpoints require a Supabase access token in `Authorization: Bearer <token>`. The backend
validates tokens against the Supabase JWKS using `SUPABASE_URL` and `SUPABASE_JWT_AUDIENCE`.

Implemented identity endpoints:

```text
GET /api/v1/auth/me
GET /api/v1/profile
PATCH /api/v1/profile
GET /api/v1/organizations
POST /api/v1/organizations
GET /api/v1/organizations/{organization_id}
PATCH /api/v1/organizations/{organization_id}
GET /api/v1/organizations/{organization_id}/members
POST /api/v1/organizations/{organization_id}/members
PATCH /api/v1/organizations/{organization_id}/members/{user_id}
DELETE /api/v1/organizations/{organization_id}/members/{user_id}
```

The backend remains country-agnostic. These endpoints manage identity and tenant boundaries only;
they do not implement AI chat, RAG, legal answers, or legal document drafting.

## Workspace APIs

Phase 3 adds matter, conversation, user-message, and audit-log APIs. Delete operations archive by
default. Message creation stores user messages only; it does not call OpenAI and does not generate
assistant responses.

Audit events are recorded for matter creation/update/archive, conversation creation/update/archive,
message creation, and authorization failures where tenant context is available. Audit metadata must
not include passwords, tokens, keys, complete document contents, or full prompts.

Production guardrails:

- `DEBUG=true` is rejected when `APP_ENV=production`.
- `FRONTEND_URL=*` is rejected because credentialed CORS is enabled.
- Multiple frontend origins may be supplied as a comma-separated `FRONTEND_URL`.
- Supabase service-role credentials are backend-only and must never be exposed to the frontend.
