"use client";

import { useState } from "react";

import { AuthCard } from "@/components/auth/auth-card";
import { AuthMessage } from "@/components/auth/auth-message";
import { createSupabaseBrowserClient } from "@/lib/supabase-client";

export default function ResetPasswordPage() {
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setMessage(null);
    try {
      const supabase = createSupabaseBrowserClient();
      const { error: authError } = await supabase.auth.updateUser({ password });
      if (authError) {
        setError(authError.message);
        return;
      }
      setMessage("Password updated. You can now continue to the workspace.");
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Password update failed");
    }
  }

  return (
    <AuthCard title="Choose a new password" subtitle="Complete the password recovery flow.">
      <form className="flex flex-col gap-4" onSubmit={submit}>
        {error ? <AuthMessage message={error} tone="error" /> : null}
        {message ? <AuthMessage message={message} tone="success" /> : null}
        <label className="text-sm font-medium text-slate-700">
          New password
          <input
            className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2"
            minLength={8}
            onChange={(event) => setPassword(event.target.value)}
            required
            type="password"
            value={password}
          />
        </label>
        <button className="rounded-md bg-slate-950 px-4 py-2 font-semibold text-white">Update password</button>
      </form>
    </AuthCard>
  );
}
