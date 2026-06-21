"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { AuthCard } from "@/components/auth/auth-card";
import { AuthMessage } from "@/components/auth/auth-message";
import { createSupabaseBrowserClient } from "@/lib/supabase-client";

export default function SignInPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setIsSubmitting(true);
    setError(null);
    try {
      const supabase = createSupabaseBrowserClient();
      const { error: authError } = await supabase.auth.signInWithPassword({ email, password });
      if (authError) {
        setError(authError.message);
        return;
      }
      router.replace("/");
      router.refresh();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Sign in failed");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <AuthCard title="Sign in" subtitle="Use your Supabase email and password account.">
      <form className="flex flex-col gap-4" onSubmit={submit}>
        {error ? <AuthMessage message={error} tone="error" /> : null}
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
        <label className="text-sm font-medium text-slate-700">
          Password
          <input
            className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2"
            onChange={(event) => setPassword(event.target.value)}
            required
            type="password"
            value={password}
          />
        </label>
        <button className="rounded-md bg-slate-950 px-4 py-2 font-semibold text-white" disabled={isSubmitting}>
          Sign in
        </button>
        <div className="flex justify-between text-sm">
          <Link className="text-slate-600 hover:text-slate-950" href="/forgot-password">
            Forgot password
          </Link>
          <Link className="text-slate-600 hover:text-slate-950" href="/sign-up">
            Create account
          </Link>
        </div>
      </form>
    </AuthCard>
  );
}
