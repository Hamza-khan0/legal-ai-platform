# Frontend

Next.js App Router frontend for the Legal AI Platform.

```bash
npm install
cp .env.example .env.local
npm run dev
```

If the dev server starts returning repeated `500` responses with missing `.next/dev` manifest
errors, stop any existing Next dev process and run:

```bash
npm run dev:clean
```

The UI does not call OpenAI directly. It only talks to the backend API and displays a graceful
unavailable state when the backend cannot be reached.

`NEXT_PUBLIC_API_BASE_URL` is safe for browser use. `API_INTERNAL_BASE_URL` is non-public and is
used by server-side rendering when the frontend runs inside Docker.

## Authentication UI

The frontend uses Supabase Auth with only browser-safe public variables:

```env
NEXT_PUBLIC_SUPABASE_URL=
NEXT_PUBLIC_SUPABASE_ANON_KEY=
```

Implemented pages include sign-in, sign-up, forgot-password, reset-password, profile editing,
organization creation/listing, organization selection, member administration, matter listing,
matter creation, matter detail, conversation management, and user-message persistence. The browser
never receives Supabase service-role keys, OpenAI keys, Pinecone keys, database URLs, or
jurisdiction API credentials.

The conversation composer stores user messages through the backend only. It does not call OpenAI
and does not display fake assistant responses.
