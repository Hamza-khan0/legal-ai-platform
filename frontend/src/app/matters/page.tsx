"use client";

import { Archive, FilePlus, Search } from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { AppShell } from "@/components/layout/app-shell";
import { createSupabaseBrowserClient } from "@/lib/supabase-client";
import type { Matter, MatterStatus } from "@/lib/types";
import { archiveMatter, listMatters } from "@/lib/workspace-api";

const statusOptions: Array<MatterStatus | ""> = ["", "open", "pending", "closed", "archived"];

function canArchive(matter: Matter) {
  return matter.current_user_role === "owner" || matter.current_user_role === "admin";
}

export default function MattersPage() {
  const [matters, setMatters] = useState<Matter[]>([]);
  const [status, setStatus] = useState<MatterStatus | "">("");
  const [search, setSearch] = useState("");
  const [matterType, setMatterType] = useState("");
  const [jurisdictionCode, setJurisdictionCode] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const getToken = useCallback(async () => {
    const supabase = createSupabaseBrowserClient();
    const { data } = await supabase.auth.getSession();
    return data.session?.access_token ?? null;
  }, []);

  const load = useCallback(async () => {
    setError(null);
    const token = await getToken();
    if (!token) {
      setError("Session unavailable");
      setIsLoading(false);
      return;
    }
    const result = await listMatters(token, {
      status,
      search,
      matter_type: matterType,
      jurisdiction_code: jurisdictionCode,
    });
    if (result.ok) {
      setMatters(result.data);
    } else {
      setError(result.error);
    }
    setIsLoading(false);
  }, [getToken, jurisdictionCode, matterType, search, status]);

  useEffect(() => {
    async function run() {
      await load();
    }

    void run();
  }, [load]);

  async function archiveSelected(matterId: string) {
    const token = await getToken();
    if (!token) {
      setError("Session unavailable");
      return;
    }
    const result = await archiveMatter(token, matterId);
    if (result.ok) {
      setMatters((current) =>
        current.map((matter) =>
          matter.id === matterId ? { ...matter, status: "archived" } : matter,
        ),
      );
    } else {
      setError(result.error);
    }
  }

  return (
    <AppShell>
      <main className="mx-auto flex w-full max-w-6xl flex-1 flex-col gap-6 px-4 py-8 md:px-6">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h1 className="text-2xl font-semibold text-slate-950">Matters</h1>
            <p className="mt-2 text-sm text-slate-600">
              Secure case workspaces for organization-scoped legal work.
            </p>
          </div>
          <Link
            className="inline-flex items-center justify-center gap-2 rounded-md bg-slate-950 px-4 py-2 text-sm font-semibold text-white"
            href="/matters/new"
          >
            <FilePlus className="h-4 w-4" aria-hidden="true" />
            New matter
          </Link>
        </div>

        <div className="grid gap-3 rounded-lg border border-slate-200 bg-white p-4 md:grid-cols-[1fr_150px_160px_160px]">
          <label className="text-sm font-medium text-slate-700">
            Search
            <div className="mt-1 flex items-center gap-2 rounded-md border border-slate-300 px-3">
              <Search className="h-4 w-4 text-slate-400" aria-hidden="true" />
              <input
                className="h-10 w-full outline-none"
                onChange={(event) => setSearch(event.target.value)}
                value={search}
              />
            </div>
          </label>
          <label className="text-sm font-medium text-slate-700">
            Status
            <select
              className="mt-1 h-10 w-full rounded-md border border-slate-300 px-3"
              onChange={(event) => setStatus(event.target.value as MatterStatus | "")}
              value={status}
            >
              {statusOptions.map((option) => (
                <option key={option || "all"} value={option}>
                  {option || "All"}
                </option>
              ))}
            </select>
          </label>
          <label className="text-sm font-medium text-slate-700">
            Type
            <input
              className="mt-1 h-10 w-full rounded-md border border-slate-300 px-3"
              onChange={(event) => setMatterType(event.target.value)}
              value={matterType}
            />
          </label>
          <label className="text-sm font-medium text-slate-700">
            Jurisdiction
            <input
              className="mt-1 h-10 w-full rounded-md border border-slate-300 px-3"
              onChange={(event) => setJurisdictionCode(event.target.value)}
              value={jurisdictionCode}
            />
          </label>
        </div>

        {error ? <p className="rounded-md border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700">{error}</p> : null}
        {isLoading ? <p className="text-sm text-slate-500">Loading matters...</p> : null}
        {!isLoading && matters.length === 0 ? (
          <p className="rounded-lg border border-slate-200 bg-white p-6 text-sm text-slate-500">
            No matters match the current filters.
          </p>
        ) : null}

        <div className="grid gap-3">
          {matters.map((matter) => (
            <article key={matter.id} className="rounded-lg border border-slate-200 bg-white p-4">
              <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
                <div className="min-w-0">
                  <Link
                    className="text-lg font-semibold text-slate-950 hover:text-slate-700"
                    href={`/matters/${matter.id}`}
                  >
                    {matter.title}
                  </Link>
                  <p className="mt-1 text-sm text-slate-500">
                    {matter.reference_number ?? "No reference"} · {matter.status}
                  </p>
                  <p className="mt-2 text-sm text-slate-600">
                    {[matter.client_name, matter.matter_type, matter.jurisdiction_code]
                      .filter(Boolean)
                      .join(" · ") || "Matter details not set"}
                  </p>
                </div>
                {canArchive(matter) && matter.status !== "archived" ? (
                  <button
                    className="inline-flex items-center justify-center gap-2 rounded-md border border-slate-200 px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
                    onClick={() => void archiveSelected(matter.id)}
                    type="button"
                  >
                    <Archive className="h-4 w-4" aria-hidden="true" />
                    Archive
                  </button>
                ) : null}
              </div>
            </article>
          ))}
        </div>
      </main>
    </AppShell>
  );
}
