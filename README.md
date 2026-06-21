# Legal AI Platform

Country-agnostic AI legal research and drafting platform foundation. Phase 1 initialized the
architecture; Phase 2 added Supabase authentication, profiles, organizations, memberships, and
role-based access control. Phase 3 adds multi-tenant matters, conversations, user messages, and
audit logs. AI chat intelligence, uploads, OCR, RAG, legal corpus ingestion, drafting, billing, and
admin features are intentionally deferred.

The MVP jurisdiction indicator is Pakistan, but country-specific legal knowledge must enter through
a replaceable jurisdiction knowledge-base API rather than hardcoded backend logic.

## Architecture

```mermaid
flowchart TD
    Frontend[Frontend]
    Backend[Country-Agnostic Backend]
    Supabase[Supabase]
    Redis[Redis]
    Pinecone[Pinecone]
    OpenAI[OpenAI]
    Jurisdiction[Jurisdiction Knowledge Base API]

    Frontend --> Backend
    Backend --> Supabase
    Backend --> Redis
    Backend --> Pinecone
    Backend --> OpenAI
    Backend --> Jurisdiction
```

OpenAI is called only from the backend. Pinecone is used for vector retrieval. Supabase is used for
relational data, authentication, and object storage. Redis is used for temporary session and
processing state. The jurisdiction API supplies country-specific legal knowledge.

## Folders

- `backend/`: Python 3.12 FastAPI service with typed settings, health endpoints, Alembic,
  SQLAlchemy async database setup, provider interfaces, Redis temporary-memory adapter, tests,
  Ruff, and mypy.
- `frontend/`: Next.js App Router application with TypeScript, Tailwind CSS, ESLint, a responsive
  legal workspace shell, typed backend health client, and graceful backend-unavailable handling.
- `database-supabase/`: Supabase CLI workspace with foundational migration, RLS policies, schema
  docs, seed policy, and verification SQL.
- `database-pinecone/`: Pinecone index-management workspace with metadata contracts, namespace
  helpers, ingestion boundaries, docs, tests, Ruff, and mypy.

No fifth application folder such as `apps`, `packages`, `services`, or `shared` is used at the
project root. Shared backend abstractions stay inside `backend/`.

## Prerequisites

- Python 3.12
- Node.js and npm
- Docker and Docker Compose
- Supabase CLI for local database workflows
- Make for Unix-like command shortcuts

On Windows PowerShell, run the folder-level commands directly when `make` is unavailable.

## Environment Setup

```bash
cp .env.example .env
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env.local
cp database-pinecone/.env.example database-pinecone/.env
```

PowerShell:

```powershell
Copy-Item .env.example .env
Copy-Item backend/.env.example backend/.env
Copy-Item frontend/.env.example frontend/.env.local
Copy-Item database-pinecone/.env.example database-pinecone/.env
```

Frontend public variables are limited to:

```env
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
NEXT_PUBLIC_DEFAULT_JURISDICTION=pk
NEXT_PUBLIC_SUPABASE_URL=
NEXT_PUBLIC_SUPABASE_ANON_KEY=
```

`API_INTERNAL_BASE_URL` is non-public and lets server-side Next.js rendering reach the backend from
inside Docker, for example `http://backend:8000`.

Never commit real credentials. `.env` files are ignored; `.env.example` files are committed.

## Install

```bash
make install
```

PowerShell:

```powershell
Set-Location backend; python -m pip install -e ".[dev]"; Set-Location ..
Set-Location frontend; npm install; Set-Location ..
Set-Location database-pinecone; python -m pip install -e ".[dev]"; Set-Location ..
```

## Local Development

Docker:

```bash
docker compose up --build
```

Separate processes:

```bash
make backend-dev
make frontend-dev
```

URLs:

- Backend: `http://localhost:8000`
- Backend health: `http://localhost:8000/api/v1/health`
- Backend readiness: `http://localhost:8000/api/v1/health/ready`
- Frontend: `http://localhost:3000`
- Frontend API health page: `http://localhost:3000/api-health`
- Redis: `localhost:6379`

## Quality Commands

```bash
make lint
make typecheck
make test
cd frontend && npm run build
docker compose config
```

Backend:

```bash
cd backend
ruff check .
ruff format --check .
mypy .
pytest
```

Frontend:

```bash
cd frontend
npm install
npm run lint
npm run typecheck
npm run build
```

Pinecone workspace:

```bash
cd database-pinecone
ruff check .
ruff format --check .
mypy .
pytest
```

Supabase:

```bash
cd database-supabase
supabase start
supabase db reset
supabase db lint --local --schema public --fail-on error
```

## Database Setup

Supabase migrations create only foundational tables:

```text
profiles
organizations
organization_members
matters
conversations
messages
uploaded_documents
document_extractions
audit_events
jurisdiction_connections
```

Vectors are not stored in Supabase. Pinecone namespaces separate public legal corpora from private
matter documents:

```text
legal:{jurisdiction_code}:{corpus_version}
private:{organization_id}:{matter_id}
```

Private matter data must never be written to a `legal:*` namespace.

## Identity Foundation

Supabase Auth is the identity provider. The frontend uses only the Supabase URL and anon key for
sign-in, sign-up, password reset, session refresh, and logout. The backend validates Supabase access
tokens against the project JWKS and exposes protected APIs for the current user, profile, and
organization membership management.

Backend identity endpoints:

```text
GET    /api/v1/auth/me
GET    /api/v1/profile
PATCH  /api/v1/profile
GET    /api/v1/organizations
POST   /api/v1/organizations
GET    /api/v1/organizations/{organization_id}
PATCH  /api/v1/organizations/{organization_id}
GET    /api/v1/organizations/{organization_id}/members
POST   /api/v1/organizations/{organization_id}/members
PATCH  /api/v1/organizations/{organization_id}/members/{user_id}
DELETE /api/v1/organizations/{organization_id}/members/{user_id}
```

Workspace endpoints:

```text
POST   /api/v1/matters
GET    /api/v1/matters
GET    /api/v1/matters/{matter_id}
PATCH  /api/v1/matters/{matter_id}
DELETE /api/v1/matters/{matter_id}
POST   /api/v1/matters/{matter_id}/conversations
GET    /api/v1/matters/{matter_id}/conversations
GET    /api/v1/conversations/{conversation_id}
PATCH  /api/v1/conversations/{conversation_id}
DELETE /api/v1/conversations/{conversation_id}
POST   /api/v1/conversations/{conversation_id}/messages
GET    /api/v1/conversations/{conversation_id}/messages
GET    /api/v1/messages/{message_id}
GET    /api/v1/organizations/{organization_id}/audit-events
GET    /api/v1/matters/{matter_id}/audit-events
```

Organization roles are `owner`, `admin`, `lawyer`, `staff`, and `viewer`. Owners can manage owners,
members, and organization settings. Admins can manage non-owner members and organization settings.
Lawyers can create and update matters, conversations, and user messages. Staff can read matters and
update permitted operational matter fields. Viewers are read-only. Backend service rules and
Supabase triggers prevent removing the final active owner.

## Security Boundaries

- Browser code never calls OpenAI directly.
- Browser code never receives Supabase service-role, Pinecone, OpenAI, database, or jurisdiction API
  credentials.
- Backend readiness reports configuration states without printing secrets or connection strings.
- Credentialed CORS rejects wildcard frontend origins.
- Supabase JWTs are verified by the backend before protected API access.
- Supabase service-role keys are backend-only and must never use a publishable anon key value.
- Supabase RLS restricts organization, matter, conversation, message, document, extraction, audit,
  and jurisdiction-connection data.
- Authenticated users can only access organizations they belong to; organization membership writes
  are constrained to owner/admin policy checks and backend service authorization.
- Destructive Pinecone index deletion requires `PINECONE_CONFIRM_DELETE=true`.

## Country-Agnostic Rules

Do not hardcode country-specific Acts, courts, provinces, citation formats, legal prompts, document
templates, Pinecone index names, Supabase project URLs, OpenAI model names, or credentials in core
application logic. The visible Pakistan MVP label is presentation configuration; legal knowledge
must come from the jurisdiction API.

## Current Status

Current foundation includes:

- backend health/readiness endpoints;
- typed configuration and safe local startup without external credentials;
- Supabase JWT validation and protected backend auth dependencies;
- profile APIs and organization/member RBAC APIs;
- matter, conversation, message, and audit-event APIs with tenant authorization;
- frontend auth pages for sign-in, sign-up, password reset, profile editing, organization creation,
  organization switching, member administration, matter creation/listing/detail, conversation
  management, and user-message persistence;
- backend service abstractions for LLM, vector store, jurisdiction API, object storage, document
  processing, and temporary memory;
- frontend application shell and backend health display;
- Supabase foundational schema, profile creation trigger, referential integrity, RLS policies, and
  final-owner protection;
- Pinecone metadata and namespace contracts;
- Docker Compose for backend, frontend, and Redis;
- Makefile, pre-commit hooks, environment examples, and workspace documentation.

## Known Limitations

- External OpenAI, Pinecone, Supabase, and jurisdiction API credentials are not configured by
  default.
- Local Supabase reset/lint requires Docker Desktop or another Docker daemon to be running.
- Pinecone management commands require real Pinecone credentials and are not executed by unit tests.

## Deferred Features

- Email invitations and full user lifecycle administration.
- Real chat APIs, streaming responses, assistant/tool messages, and prompt orchestration.
- Document uploads, OCR, extraction, embeddings, RAG, and ingestion.
- Legal corpus scraping or Pakistani legal data loading.
- Drafting generation, billing, admin portals, and production deployment.
