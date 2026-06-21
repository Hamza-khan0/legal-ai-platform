"use client";

import { useEffect, useState } from "react";

import { AppShell } from "@/components/layout/app-shell";
import { getProfile, updateProfile } from "@/lib/identity-api";
import { createSupabaseBrowserClient } from "@/lib/supabase-client";
import type { Profile } from "@/lib/types";

export default function ProfilePage() {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [fullName, setFullName] = useState("");
  const [avatarUrl, setAvatarUrl] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function getToken() {
    const supabase = createSupabaseBrowserClient();
    const { data } = await supabase.auth.getSession();
    return data.session?.access_token ?? null;
  }

  useEffect(() => {
    async function load() {
      const token = await getToken();
      if (!token) {
        setError("Session unavailable");
        return;
      }
      const result = await getProfile(token);
      if (result.ok) {
        setProfile(result.data);
        setFullName(result.data.full_name ?? "");
        setAvatarUrl(result.data.avatar_url ?? "");
      } else {
        setError(result.error);
      }
    }

    load().catch((caught: unknown) => {
      setError(caught instanceof Error ? caught.message : "Unable to load profile");
    });
  }, []);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setMessage(null);
    const token = await getToken();
    if (!token) {
      setError("Session unavailable");
      return;
    }
    const result = await updateProfile(token, {
      full_name: fullName,
      avatar_url: avatarUrl,
    });
    if (result.ok) {
      setProfile(result.data);
      setMessage("Profile updated");
    } else {
      setError(result.error);
    }
  }

  return (
    <AppShell>
      <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col gap-6 px-4 py-8 md:px-6">
        <div>
          <h1 className="text-2xl font-semibold text-slate-950">Profile</h1>
          <p className="mt-2 text-sm text-slate-600">Edit permitted profile fields.</p>
        </div>
        {error ? <p className="rounded-md border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700">{error}</p> : null}
        {message ? <p className="rounded-md border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-700">{message}</p> : null}
        <form className="grid gap-4 rounded-lg border border-slate-200 bg-white p-4" onSubmit={submit}>
          <label className="text-sm font-medium text-slate-700">
            Email
            <input
              className="mt-1 w-full rounded-md border border-slate-200 bg-slate-50 px-3 py-2 text-slate-500"
              disabled
              value={profile?.email ?? ""}
            />
          </label>
          <label className="text-sm font-medium text-slate-700">
            Full name
            <input
              className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2"
              onChange={(event) => setFullName(event.target.value)}
              value={fullName}
            />
          </label>
          <label className="text-sm font-medium text-slate-700">
            Avatar URL
            <input
              className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2"
              onChange={(event) => setAvatarUrl(event.target.value)}
              value={avatarUrl}
            />
          </label>
          <button className="justify-self-start rounded-md bg-slate-950 px-4 py-2 font-semibold text-white">
            Save profile
          </button>
        </form>
      </main>
    </AppShell>
  );
}
