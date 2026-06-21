"use client";

import { LogOut, Plus, UserCircle } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { getBackendHealth } from "@/lib/api-client";
import { getCurrentUser } from "@/lib/identity-api";
import { env } from "@/lib/env";
import { getJurisdictionLabel } from "@/lib/jurisdiction";
import { createSupabaseBrowserClient } from "@/lib/supabase-client";
import type { AuthMe, HealthResponse, Result } from "@/lib/types";

export function Topbar() {
  const router = useRouter();
  const [health, setHealth] = useState<Result<HealthResponse> | null>(null);
  const [currentUser, setCurrentUser] = useState<AuthMe | null>(null);
  const [authError, setAuthError] = useState<string | null>(null);
  const jurisdictionLabel = getJurisdictionLabel(env.defaultJurisdiction);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      const supabase = createSupabaseBrowserClient();
      const [{ data: sessionData }, healthResult] = await Promise.all([
        supabase.auth.getSession(),
        getBackendHealth(),
      ]);
      if (cancelled) {
        return;
      }
      setHealth(healthResult);
      const token = sessionData.session?.access_token;
      if (!token) {
        setAuthError("Session unavailable");
        return;
      }
      const userResult = await getCurrentUser(token);
      if (cancelled) {
        return;
      }
      if (userResult.ok) {
        setCurrentUser(userResult.data);
      } else {
        setAuthError(userResult.error);
      }
    }

    load().catch((error: unknown) => {
      setAuthError(error instanceof Error ? error.message : "Unable to load session");
    });

    return () => {
      cancelled = true;
    };
  }, []);

  async function logout() {
    const supabase = createSupabaseBrowserClient();
    await supabase.auth.signOut();
    router.replace("/sign-in");
    router.refresh();
  }

  return (
    <header className="flex min-h-16 items-center justify-between gap-4 border-b border-slate-200 bg-white px-4 md:px-6">
      <div className="min-w-0">
        <p className="truncate text-sm font-semibold text-slate-950 md:hidden">Legal AI Platform</p>
        <p className="text-sm font-medium text-slate-600">{jurisdictionLabel}</p>
      </div>

      <div className="flex min-w-0 items-center gap-2 md:gap-3">
        <Link
          aria-label="New matter"
          className="flex h-9 w-9 items-center justify-center rounded-md border border-slate-200 text-slate-700 transition hover:bg-slate-100 md:hidden"
          href="/matters/new"
          title="New matter"
        >
          <Plus className="h-4 w-4" aria-hidden="true" />
        </Link>
        <Link className="text-sm font-medium text-slate-600 hover:text-slate-950" href="/matters">
          Matters
        </Link>
        <Link
          className="text-sm font-medium text-slate-600 hover:text-slate-950"
          href="/organizations"
        >
          Organizations
        </Link>
        {currentUser?.organizations.length ? (
          <select
            aria-label="Organization selector"
            className="hidden max-w-44 rounded-md border border-slate-200 bg-white px-2 py-1 text-sm text-slate-700 md:block"
            onChange={(event) => {
              if (event.target.value) {
                router.push(`/organizations/${event.target.value}/members`);
              }
            }}
            value=""
          >
            <option value="">Select organization</option>
            {currentUser.organizations.map((organization) => (
              <option key={organization.id} value={organization.id}>
                {organization.name}
              </option>
            ))}
          </select>
        ) : null}
        <Link className="hidden text-sm font-medium text-slate-600 hover:text-slate-950 sm:inline" href="/api-health">
          API health
        </Link>
        <span
          className={
            health?.ok
              ? "hidden rounded-full bg-emerald-50 px-3 py-1 text-xs font-medium text-emerald-700 sm:inline"
              : "hidden rounded-full bg-amber-50 px-3 py-1 text-xs font-medium text-amber-700 sm:inline"
          }
        >
          {health?.ok ? "Backend online" : "Backend unavailable"}
        </span>
        <Link
          className="hidden max-w-56 items-center gap-2 truncate text-sm text-slate-600 hover:text-slate-950 lg:flex"
          href="/profile"
        >
          <UserCircle className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span className="truncate">
            {currentUser?.profile?.full_name ?? currentUser?.email ?? authError ?? "Loading"}
          </span>
        </Link>
        <button
          aria-label="Log out"
          className="flex h-9 w-9 items-center justify-center rounded-md text-slate-600 transition hover:bg-slate-100 hover:text-slate-950"
          onClick={logout}
          title="Log out"
          type="button"
        >
          <LogOut className="h-4 w-4" aria-hidden="true" />
        </button>
      </div>
    </header>
  );
}
