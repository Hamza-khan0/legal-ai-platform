"use client";

import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

import { AppShell } from "@/components/layout/app-shell";
import { addMember, listMembers, removeMember, updateMember } from "@/lib/identity-api";
import { createSupabaseBrowserClient } from "@/lib/supabase-client";
import type { OrganizationMember, OrganizationRole } from "@/lib/types";

const ROLES: OrganizationRole[] = ["owner", "admin", "lawyer", "staff", "viewer"];

export default function OrganizationMembersPage() {
  const params = useParams<{ organizationId: string }>();
  const organizationId = params.organizationId;
  const [members, setMembers] = useState<OrganizationMember[]>([]);
  const [userId, setUserId] = useState("");
  const [role, setRole] = useState<OrganizationRole>("viewer");
  const [error, setError] = useState<string | null>(null);

  const getToken = useCallback(async () => {
    const supabase = createSupabaseBrowserClient();
    const { data } = await supabase.auth.getSession();
    return data.session?.access_token ?? null;
  }, []);

  const loadMembers = useCallback(async () => {
    const token = await getToken();
    if (!token) {
      setError("Session unavailable");
      return;
    }
    const result = await listMembers(token, organizationId);
    if (result.ok) {
      setMembers(result.data);
    } else {
      setError(result.error);
    }
  }, [getToken, organizationId]);

  useEffect(() => {
    let cancelled = false;

    async function run() {
      try {
        await loadMembers();
      } catch (caught) {
        if (!cancelled) {
          setError(caught instanceof Error ? caught.message : "Unable to load members");
        }
      }
    }

    void run();

    return () => {
      cancelled = true;
    };
  }, [loadMembers]);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const token = await getToken();
    if (!token) {
      setError("Session unavailable");
      return;
    }
    const result = await addMember(token, organizationId, { user_id: userId, role });
    if (result.ok) {
      setMembers((current) => [...current.filter((member) => member.user_id !== userId), result.data]);
      setUserId("");
    } else {
      setError(result.error);
    }
  }

  async function changeRole(member: OrganizationMember, nextRole: OrganizationRole) {
    const token = await getToken();
    if (!token) {
      setError("Session unavailable");
      return;
    }
    const result = await updateMember(token, organizationId, member.user_id, { role: nextRole });
    if (result.ok) {
      setMembers((current) => current.map((item) => (item.user_id === member.user_id ? result.data : item)));
    } else {
      setError(result.error);
    }
  }

  async function remove(userIdToRemove: string) {
    const token = await getToken();
    if (!token) {
      setError("Session unavailable");
      return;
    }
    const result = await removeMember(token, organizationId, userIdToRemove);
    if (result.ok) {
      setMembers((current) => current.filter((member) => member.user_id !== userIdToRemove));
    } else {
      setError(result.error);
    }
  }

  return (
    <AppShell>
      <main className="mx-auto flex w-full max-w-5xl flex-1 flex-col gap-6 px-4 py-8 md:px-6">
        <div>
          <h1 className="text-2xl font-semibold text-slate-950">Organization members</h1>
          <p className="mt-2 text-sm text-slate-600">Add existing users and manage initial workspace roles.</p>
        </div>
        {error ? <p className="rounded-md border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700">{error}</p> : null}
        <form className="grid gap-3 rounded-lg border border-slate-200 bg-white p-4 md:grid-cols-[1fr_180px_auto]" onSubmit={submit}>
          <label className="text-sm font-medium text-slate-700">
            Existing user ID
            <input
              className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2"
              onChange={(event) => setUserId(event.target.value)}
              required
              value={userId}
            />
          </label>
          <label className="text-sm font-medium text-slate-700">
            Role
            <select
              className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2"
              onChange={(event) => setRole(event.target.value as OrganizationRole)}
              value={role}
            >
              {ROLES.map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </select>
          </label>
          <button className="self-end rounded-md bg-slate-950 px-4 py-2 font-semibold text-white">Add member</button>
        </form>

        <div className="grid gap-3">
          {members.map((member) => (
            <article key={member.user_id} className="rounded-lg border border-slate-200 bg-white p-4">
              <div className="grid gap-3 md:grid-cols-[1fr_180px_auto] md:items-center">
                <div>
                  <h2 className="font-semibold text-slate-950">{member.full_name ?? member.email ?? member.user_id}</h2>
                  <p className="text-sm text-slate-500">{member.status}</p>
                </div>
                <select
                  className="rounded-md border border-slate-300 px-3 py-2 text-sm"
                  onChange={(event) => changeRole(member, event.target.value as OrganizationRole)}
                  value={member.role}
                >
                  {ROLES.map((item) => (
                    <option key={item} value={item}>
                      {item}
                    </option>
                  ))}
                </select>
                <button
                  className="rounded-md border border-slate-200 px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
                  onClick={() => remove(member.user_id)}
                  type="button"
                >
                  Remove
                </button>
              </div>
            </article>
          ))}
        </div>
      </main>
    </AppShell>
  );
}
