"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

import { AppShell } from "@/components/layout/app-shell";
import { listOrganizations } from "@/lib/identity-api";
import { createSupabaseBrowserClient } from "@/lib/supabase-client";
import type { Organization } from "@/lib/types";
import { createMatter } from "@/lib/workspace-api";

export default function NewMatterPage() {
  const router = useRouter();
  const [organizations, setOrganizations] = useState<Organization[]>([]);
  const [organizationId, setOrganizationId] = useState("");
  const [title, setTitle] = useState("");
  const [referenceNumber, setReferenceNumber] = useState("");
  const [clientName, setClientName] = useState("");
  const [matterType, setMatterType] = useState("");
  const [jurisdictionCode, setJurisdictionCode] = useState("");
  const [description, setDescription] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isSaving, setIsSaving] = useState(false);

  const getToken = useCallback(async () => {
    const supabase = createSupabaseBrowserClient();
    const { data } = await supabase.auth.getSession();
    return data.session?.access_token ?? null;
  }, []);

  useEffect(() => {
    async function load() {
      const token = await getToken();
      if (!token) {
        setError("Session unavailable");
        return;
      }
      const result = await listOrganizations(token);
      if (result.ok) {
        setOrganizations(result.data);
        setOrganizationId(result.data[0]?.id ?? "");
      } else {
        setError(result.error);
      }
    }
    void load();
  }, [getToken]);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setIsSaving(true);
    const token = await getToken();
    if (!token || !organizationId) {
      setError("Choose an organization before creating a matter.");
      setIsSaving(false);
      return;
    }
    const result = await createMatter(token, {
      organization_id: organizationId,
      title,
      reference_number: referenceNumber || undefined,
      client_name: clientName || undefined,
      matter_type: matterType || undefined,
      jurisdiction_code: jurisdictionCode || undefined,
      description: description || undefined,
    });
    setIsSaving(false);
    if (result.ok) {
      router.push(`/matters/${result.data.id}`);
    } else {
      setError(result.error);
    }
  }

  return (
    <AppShell>
      <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col gap-6 px-4 py-8 md:px-6">
        <div>
          <h1 className="text-2xl font-semibold text-slate-950">New matter</h1>
          <p className="mt-2 text-sm text-slate-600">Create an organization-scoped case workspace.</p>
        </div>
        <form className="grid gap-4 rounded-lg border border-slate-200 bg-white p-5" onSubmit={submit}>
          <label className="text-sm font-medium text-slate-700">
            Organization
            <select
              className="mt-1 h-10 w-full rounded-md border border-slate-300 px-3"
              onChange={(event) => setOrganizationId(event.target.value)}
              required
              value={organizationId}
            >
              <option value="">Select organization</option>
              {organizations.map((organization) => (
                <option key={organization.id} value={organization.id}>
                  {organization.name}
                </option>
              ))}
            </select>
          </label>
          <label className="text-sm font-medium text-slate-700">
            Title
            <input className="mt-1 h-10 w-full rounded-md border border-slate-300 px-3" onChange={(event) => setTitle(event.target.value)} required value={title} />
          </label>
          <div className="grid gap-4 sm:grid-cols-2">
            <label className="text-sm font-medium text-slate-700">
              Reference number
              <input className="mt-1 h-10 w-full rounded-md border border-slate-300 px-3" onChange={(event) => setReferenceNumber(event.target.value)} value={referenceNumber} />
            </label>
            <label className="text-sm font-medium text-slate-700">
              Client name
              <input className="mt-1 h-10 w-full rounded-md border border-slate-300 px-3" onChange={(event) => setClientName(event.target.value)} value={clientName} />
            </label>
            <label className="text-sm font-medium text-slate-700">
              Matter type
              <input className="mt-1 h-10 w-full rounded-md border border-slate-300 px-3" onChange={(event) => setMatterType(event.target.value)} value={matterType} />
            </label>
            <label className="text-sm font-medium text-slate-700">
              Jurisdiction code
              <input className="mt-1 h-10 w-full rounded-md border border-slate-300 px-3" onChange={(event) => setJurisdictionCode(event.target.value)} value={jurisdictionCode} />
            </label>
          </div>
          <label className="text-sm font-medium text-slate-700">
            Description
            <textarea className="mt-1 min-h-28 w-full rounded-md border border-slate-300 px-3 py-2" onChange={(event) => setDescription(event.target.value)} value={description} />
          </label>
          {error ? <p className="rounded-md border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700">{error}</p> : null}
          <button className="rounded-md bg-slate-950 px-4 py-2 font-semibold text-white" disabled={isSaving}>
            {isSaving ? "Creating..." : "Create matter"}
          </button>
        </form>
      </main>
    </AppShell>
  );
}
