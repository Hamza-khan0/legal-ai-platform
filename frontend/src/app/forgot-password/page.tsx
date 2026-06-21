"use client";

import { useState } from "react";

import { AuthCard } from "@/components/auth/auth-card";
import { AuthMessage } from "@/components/auth/auth-message";
import { createSupabaseBrowserClient } from "@/lib/supabase-client";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setMessage(null);
    try {
      const supabase = createSupabaseBrowserClient();
      const { error: authError } = await supabase.auth.resetPasswordForEmail(email, {
        redirectTo: `${window.location.origin}/reset-password`,
      });
      if (authError) {
        setError(authError.message);
        return;
      }
      setMessage("Password reset email sent if the account exists.");
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Password reset request failed");
    }
  }

  return (
    <AuthCard title="Reset password" subtitle="Request a secure password reset email.">
      <form className="flex flex-col gap-4" onSubmit={submit}>
        {error ? <AuthMessage message={error} tone="error" /> : null}
        {message ? <AuthMessage message={message} tone="success" /> : null}
        <label className="text-sm font-medium text-slate-700">
          Email
          <input
            className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2"
            onChange={(event) => setEmail(event.target.value)}
            required
            type="email"
            value={email}
          />
        </label>
        <button className="rounded-md bg-slate-950 px-4 py-2 font-semibold text-white">Send reset email</button>
      </form>
    </AuthCard>
  );
}
