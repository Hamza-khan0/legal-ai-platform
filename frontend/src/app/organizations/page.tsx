"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { AppShell } from "@/components/layout/app-shell";
import { createOrganization, listOrganizations } from "@/lib/identity-api";
import { createSupabaseBrowserClient } from "@/lib/supabase-client";
import type { Organization } from "@/lib/types";

export default function OrganizationsPage() {
  const [organizations, setOrganizations] = useState<Organization[]>([]);
  const [name, setName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const getToken = useCallback(async () => {
    const supabase = createSupabaseBrowserClient();
    const { data } = await supabase.auth.getSession();
    return data.session?.access_token ?? null;
  }, []);

  const loadOrganizations = useCallback(async () => {
    setError(null);
    const token = await getToken();
    if (!token) {
      setError("Session unavailable");
      setIsLoading(false);
      return;
    }
    const result = await listOrganizations(token);
    if (result.ok) {
      setOrganizations(result.data);
    } else {
      setError(result.error);
    }
    setIsLoading(false);
  }, [getToken]);

  useEffect(() => {
    let cancelled = false;

    async function run() {
      try {
        await loadOrganizations();
      } catch (caught) {
        if (!cancelled) {
          setError(caught instanceof Error ? caught.message : "Unable to load organizations");
          setIsLoading(false);
        }
      }
    }

    void run();

    return () => {
      cancelled = true;
    };
  }, [loadOrganizations]);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const token = await getToken();
    if (!token) {
      setError("Session unavailable");
      return;
    }
    const result = await createOrganization(token, { name });
    if (result.ok) {
      setName("");
      setOrganizations((current) => [...current, result.data]);
    } else {
      setError(result.error);
    }
  }

  return (
    <AppShell>
      <main className="mx-auto flex w-full max-w-5xl flex-1 flex-col gap-6 px-4 py-8 md:px-6">
        <div>
          <h1 className="text-2xl font-semibold text-slate-950">Organizations</h1>
          <p className="mt-2 text-sm text-slate-600">Create and select the workspace boundary for legal work.</p>
        </div>

        <form className="flex flex-col gap-3 rounded-lg border border-slate-200 bg-white p-4 sm:flex-row" onSubmit={submit}>
          <label className="flex-1 text-sm font-medium text-slate-700">
            Organization name
            <input
              className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2"
              onChange={(event) => setName(event.target.value)}
              required
              value={name}
            />
          </label>
          <button className="self-end rounded-md bg-slate-950 px-4 py-2 font-semibold text-white">
            Create organization
          </button>
        </form>

        {error ? <p className="rounded-md border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700">{error}</p> : null}
        {isLoading ? <p className="text-sm text-slate-500">Loading organizations...</p> : null}
        {!isLoading && organizations.length === 0 ? (
          <p className="rounded-lg border border-slate-200 bg-white p-6 text-sm text-slate-500">No organizations yet.</p>
        ) : null}
        <div className="grid gap-3">
          {organizations.map((organization) => (
            <article key={organization.id} className="rounded-lg border border-slate-200 bg-white p-4">
              <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <h2 className="font-semibold text-slate-950">{organization.name}</h2>
                  <p className="text-sm text-slate-500">Role: {organization.current_user_role}</p>
                </div>
                <Link
                  className="rounded-md border border-slate-200 px-3 py-2 text-center text-sm font-medium text-slate-700 hover:bg-slate-100"
                  href={`/organizations/${organization.id}/members`}
                >
                  Manage members
                </Link>
              </div>
            </article>
          ))}
        </div>
      </main>
    </AppShell>
  );
}
