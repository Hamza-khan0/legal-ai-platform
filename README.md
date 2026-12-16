# Legal AI Platform

**A multi-tenant workspace foundation for legal teams: organisations, roles, matters, conversations, private documents and an audit trail, with defined connection points for AI and country-specific law.**

![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB)
![FastAPI](https://img.shields.io/badge/API-FastAPI-009688)
![Next.js](https://img.shields.io/badge/Frontend-Next.js-000000)
![TypeScript](https://img.shields.io/badge/Language-TypeScript-3178C6)
![Supabase](https://img.shields.io/badge/Database-Supabase-3FCF8E)

> **There is no AI output in this version.** The platform stores a user's messages but does not generate replies. The language-model, vector-search and legal-knowledge adapters exist as code and are not connected to an endpoint.

**Contents:** [Why this exists](#why-this-exists) · [What it does](#what-it-does) · [Architecture](#architecture) · [How the components communicate](#how-the-components-communicate) · [Tech stack](#tech-stack) · [Engineering decisions](#engineering-decisions-worth-noting) · [Project structure](#project-structure) · [Getting started](#getting-started) · [Testing](#testing) · [Status and limitations](#status-and-limitations)

## Why this exists

A legal assistant handles confidential material for many clients at once. Before it can answer anything, it has to know who is asking, which organisation and matter they belong to, what they may see, and what to record. This repository builds that layer first. It also keeps the law of any one country out of the core: Pakistan (`pk`) is only the default jurisdiction label, and legal knowledge is meant to come from a separate, replaceable service.

## What it does

- **Accounts and profiles** through Supabase Auth, with sign-up, sign-in and password reset pages.
- **Organisations and roles.** Members are owner, admin, lawyer, staff or viewer, and each role has a fixed set of permissions.
- **Matters** with references, status, search and archiving. Deleting a matter archives it.
- **Conversations and messages** inside a matter, with an order assigned by the database. API clients can send an idempotency key so that a retry does not create a duplicate.
- **Private documents (API only).** Files are validated, hashed, stored in a private bucket and downloaded through short-lived signed links.
- **Audit events** for changes and denied actions, protected from update and deletion by database triggers.
- **Vector-index tooling** that keeps public legal text and private client text in separate namespaces.

## Architecture

```mermaid
flowchart TD
    B["Next.js frontend<br/>frontend/src"] -->|"sign in"| SA["Supabase Auth"]
    SA -->|"access token"| B
    B -->|"REST with bearer token"| API["FastAPI routes<br/>backend/app/api/v1"]
    API --> JWT["Token verifier<br/>auth/jwt.py"]
    JWT -->|"public signing keys"| SA
    API --> SVC["Services<br/>services/"]
    SVC --> PERM["Role permissions<br/>auth/permissions.py"]
    SVC --> REPO["Repositories<br/>repositories/"]
    REPO --> DB[("Supabase Postgres<br/>tables, triggers, RLS")]
    SVC --> ST[("Private storage bucket")]
    SVC -.->|"not connected yet"| ADP["Adapters: OpenAI, Redis,<br/>Pinecone, jurisdiction API"]
    ING["Pinecone tooling<br/>database-pinecone/"] --> PC[("Pinecone index")]
```

The dotted line marks code that exists but that no endpoint calls.

## How the components communicate

The browser and backend communicate over **REST with a bearer token**. Inside the backend, layers are ordinary **async Python calls that pass typed objects**: Pydantic models at the HTTP edge, then service and repository calls. Postgres holds the shared state. There is no message queue or event bus.

| Component | Job | Receives | Produces | Hands off to |
|---|---|---|---|---|
| [`workspace-api.ts`](frontend/src/lib/workspace-api.ts), [`identity-api.ts`](frontend/src/lib/identity-api.ts) | Typed browser clients | User actions, Supabase session | `/api/v1` requests | FastAPI routes |
| [`request_id.py`](backend/app/middleware/request_id.py) | Give each request an ID | HTTP request | `x-request-id` | Routes and audit records |
| [`jwt.py`](backend/app/auth/jwt.py) | Verify signature, audience and issuer | Bearer token | Authenticated user | Routes |
| [`endpoints/`](backend/app/api/v1/endpoints) | Validate input and shape responses | JSON or file upload | Schema objects | Services |
| [`workspace.py`](backend/app/services/workspace.py) | Rules for matters, conversations and messages | User, request, audit context | Saved record or HTTP error | Permissions, repository |
| [`identity.py`](backend/app/services/identity.py) | Rules for profiles, organisations and members | User, request, audit context | Saved record or HTTP error | Permissions, repository |
| [`documents/service.py`](backend/app/services/documents/service.py) | Validate, store and expire files | Upload, matter, retention choice | Document record, signed link | Repository, storage |
| [`permissions.py`](backend/app/auth/permissions.py) | Map roles to permissions | Role, required permission | Allow or deny | Calling service |
| [`repositories/`](backend/app/repositories) | Run parameterised SQL | Validated values | Rows | Postgres |
| [Migrations](database-supabase/supabase/migrations) | Enforce rules in the database | Writes | Sequence numbers, rejected changes | Stored state |

### One request, start to finish

This is what happens when a lawyer sends a message.

```mermaid
sequenceDiagram
    actor U as User
    participant W as Next.js page
    participant A as FastAPI route
    participant J as Token verifier
    participant S as WorkspaceService
    participant R as Repository
    participant D as Postgres
    U->>W: write a message
    W->>A: POST conversation message with bearer token
    A->>J: verify token
    J-->>A: authenticated user
    A->>S: create message with audit context
    S->>R: load conversation and membership
    R->>D: select
    D-->>S: conversation and role
    alt not a member
        S-->>W: 404
    else role lacks permission
        S->>R: record the denied action
        S-->>W: 403
    else allowed
        S->>R: insert with role set to user
        R->>D: insert, or reuse the row for a repeated key
        D->>D: trigger assigns the sequence number
        S->>R: write audit event
        S-->>W: saved message
    end
    Note over W,D: No assistant reply is generated in this version
```

### Failure handling

| Situation | Response |
|---|---|
| Missing or invalid token | The request is rejected before a service runs |
| User is outside the organisation | `404`, so the response does not confirm that the record exists |
| Role is too weak to make a change | `403`, with an audit event |
| Duplicate matter reference | `409` |
| Message sent twice with the same idempotency key | The existing row is returned. The included frontend does not send a key yet. |
| File has a wrong type, mismatched content or excessive size | Rejected before storage |
| Storage upload fails | The document record is marked `failed` |
| The last active owner would be removed | A database trigger refuses the change |

## Tech stack

| Layer | Technology | Used for |
|---|---|---|
| Frontend | Next.js, React, TypeScript, Tailwind CSS | Account, organisation, matter and conversation pages |
| API | FastAPI, Pydantic | Versioned REST endpoints and validation |
| Data access | SQLAlchemy async, asyncpg | Parameterised SQL in repositories |
| Identity | Supabase Auth, JSON Web Tokens | Sign-in and signed access tokens |
| Database | Supabase Postgres | Tables, triggers and row-level security (RLS) |
| Files | Supabase Storage | Private document bucket |
| Vector tooling | Pinecone | Namespaces, metadata checks and index management |
| Local services | Docker Compose, Supabase CLI | Development environment |
| Quality | pytest, Ruff, mypy, ESLint | Tests and static checks |

Redis and OpenAI adapters are included but unused by the API.

## Engineering decisions worth noting

- **Country law stays outside the core.** [`jurisdiction/client.py`](backend/app/services/jurisdiction/client.py) defines an HTTP contract, so another country can supply its own knowledge service. The cost is another service to run, and none is included here.
- **Access rules exist in two places.** Services check roles, and the database has RLS policies. Two sets of rules must be kept in step. The backend's own database connection may bypass RLS, depending on its database role, so the service checks remain the main gate there.
- **Public and private vectors cannot share a namespace.** Public text uses `legal:{jurisdiction}:{corpus_version}` and client text uses `private:{organization}:{matter}`. [`namespaces.py`](database-pinecone/src/namespaces.py) builds the names. Searching both will take two queries.
- **The database assigns message order.** A trigger locks the conversation and gives the next number, so simultaneous sends cannot claim the same position. Writes to one conversation are therefore serial.
- **External services sit behind interfaces.** Storage, language model, memory and vector search can be replaced or faked in tests. Several of these interfaces are still ahead of any feature that uses them.

## Project structure

```text
backend/
  app/api/v1/           routes and versioned endpoints
  app/auth/             token verification and role permissions
  app/services/         business rules and external adapters
  app/repositories/     SQL access
  tests/                API, service and migration tests
frontend/
  src/app/              pages
  src/components/       layout, auth and chat components
  src/lib/              API and Supabase clients
database-supabase/
  supabase/migrations/  schema, triggers and RLS policies
  docs/                 schema, security and retention notes
database-pinecone/
  src/                  index and namespace tools
  ingestion/            metadata, chunking and embedding contracts
  docs/                 index and namespace design
```

More detail: [schema](database-supabase/docs/schema.md), [security](database-supabase/docs/security.md), [retention](database-supabase/docs/data-retention.md), [namespaces](database-pinecone/docs/namespace-strategy.md).

## Getting started

**Prerequisites:** Python 3.12, Node.js with npm, Docker, and the [Supabase CLI](https://supabase.com/docs/guides/cli).

```bash
git clone https://github.com/Hamza-khan0/legal-ai-platform.git
cd legal-ai-platform
cp .env.example .env
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env.local
cp database-pinecone/.env.example database-pinecone/.env
```

On Windows PowerShell, use `Copy-Item` in place of `cp`.

Start the local database. `db reset` **deletes local data** and applies the migrations again.

```bash
cd database-supabase
supabase start
supabase db reset
cd ..
```

Copy the local URLs and keys that Supabase prints into the environment files. Then start the backend and frontend in separate terminals:

```bash
cd backend
python -m pip install -e ".[dev]"
python -m uvicorn app.main:app --reload --port 8000
```

```bash
cd frontend
npm install
npm run dev
```

Docker Compose can run both with `docker compose up --build`. Inside a container, `127.0.0.1` is the container itself, so `DATABASE_URL` and `SUPABASE_URL` in the root `.env` must use addresses the backend container can reach.

| Address | What it is |
|---|---|
| http://localhost:3000 | Frontend |
| http://localhost:8000/api/v1/health | Backend health |
| http://localhost:8000/api/v1/health/ready | Which services are configured. It does not test the connections. |

### Environment variables

| Variable | Purpose | Required |
|---|---|---|
| `DATABASE_URL` | Backend Postgres connection | For all saved data |
| `SUPABASE_URL` | Supabase project, also used to verify tokens | For signed-in routes |
| `SUPABASE_ANON_KEY` | Public Supabase key | For Supabase access |
| `SUPABASE_SERVICE_ROLE_KEY` | Server-side storage access. Never expose it to the browser. | For documents |
| `FRONTEND_URL` | Allowed browser origin. A wildcard is rejected. | Defaults to `http://localhost:3000` |
| `NEXT_PUBLIC_API_BASE_URL` | Backend address for the browser | Yes |
| `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Browser sign-in | Yes |
| `DEFAULT_JURISDICTION` | Default label, `pk` | No |
| `MAX_UPLOAD_SIZE_MB`, `TEMPORARY_DOCUMENT_TTL_SECONDS` | File size and expiry limits | No |
| `REDIS_URL`, `OPENAI_*`, `JURISDICTION_API_*` | Adapters that are not connected yet | No |
| `PINECONE_*` | Vector-index tooling | Only for `database-pinecone` |

The backend starts without credentials, but routes that need them return an error.

## Testing

```bash
cd backend
python -m pytest
cd ../database-pinecone
python -m pip install -e ".[dev]"
python -m pytest
```

With `make` available, `make test`, `make lint` and `make typecheck` run the checks for the whole repository. The frontend has linting and type checks but no automated tests.

Backend tests use in-memory substitutes for the database and parse the SQL migrations. They do not run against a live Supabase project.

## Status and limitations

**Built:** identity, organisations, roles, matters, conversations, user messages, audit events, the document API, database policies and the frontend pages for everything except documents.

**Not connected or incomplete:**

- No AI replies, legal search or document text extraction.
- The OpenAI, Redis and jurisdiction clients are implemented but no endpoint uses them. Vector queries are deliberately disabled.
- The document API has no frontend, and the composer's attachment icon does nothing. The chat box on the home page is also a placeholder.
- Uploaded files are **not scanned for malware**. The development scanner reports `not_configured`.
- Expired-document cleanup exists as a function, but nothing schedules it.
- The Pinecone chunker returns one chunk per document, and no embedding provider is supplied.
- Document services have no automated tests, and the full path through a live database has not been verified.
- The platform is not ready for real client data.
