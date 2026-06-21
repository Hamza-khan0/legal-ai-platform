"use client";

import { Archive, MessageSquarePlus } from "lucide-react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

import { AppShell } from "@/components/layout/app-shell";
import { createSupabaseBrowserClient } from "@/lib/supabase-client";
import type { Conversation, Matter } from "@/lib/types";
import {
  archiveConversation,
  archiveMatter,
  createConversation,
  getMatter,
  listConversations,
} from "@/lib/workspace-api";

function canWrite(matter: Matter | null) {
  return ["owner", "admin", "lawyer"].includes(matter?.current_user_role ?? "");
}

function canArchive(matter: Matter | null) {
  return matter?.current_user_role === "owner" || matter?.current_user_role === "admin";
}

export default function MatterDetailPage() {
  const router = useRouter();
  const params = useParams<{ matterId: string }>();
  const matterId = params.matterId;
  const [matter, setMatter] = useState<Matter | null>(null);
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [title, setTitle] = useState("");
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
    const [matterResult, conversationResult] = await Promise.all([
      getMatter(token, matterId),
      listConversations(token, matterId),
    ]);
    if (matterResult.ok) {
      setMatter(matterResult.data);
    } else {
      setError(matterResult.error);
    }
    if (conversationResult.ok) {
      setConversations(conversationResult.data);
    } else {
      setError(conversationResult.error);
    }
    setIsLoading(false);
  }, [getToken, matterId]);

  useEffect(() => {
    async function run() {
      await load();
    }

    void run();
  }, [load]);

  async function submitConversation(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const token = await getToken();
    if (!token) {
      setError("Session unavailable");
      return;
    }
    const result = await createConversation(token, matterId, { title: title || undefined });
    if (result.ok) {
      setTitle("");
      setConversations((current) => [result.data, ...current]);
      router.push(`/matters/${matterId}/conversations/${result.data.id}`);
    } else {
      setError(result.error);
    }
  }

  async function archiveCurrentMatter() {
    const token = await getToken();
    if (!token) {
      setError("Session unavailable");
      return;
    }
    const result = await archiveMatter(token, matterId);
    if (result.ok) {
      setMatter((current) => (current ? { ...current, status: "archived" } : current));
    } else {
      setError(result.error);
    }
  }

  async function archiveSelectedConversation(conversationId: string) {
    const token = await getToken();
    if (!token) {
      setError("Session unavailable");
      return;
    }
    const result = await archiveConversation(token, conversationId);
    if (result.ok) {
      setConversations((current) =>
        current.map((conversation) =>
          conversation.id === conversationId
            ? { ...conversation, status: "archived" }
            : conversation,
        ),
      );
    } else {
      setError(result.error);
    }
  }

  return (
    <AppShell>
      <main className="mx-auto flex w-full max-w-6xl flex-1 flex-col gap-6 px-4 py-8 md:px-6">
        {isLoading ? <p className="text-sm text-slate-500">Loading matter...</p> : null}
        {error ? <p className="rounded-md border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700">{error}</p> : null}
        {matter ? (
          <>
            <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
              <div>
                <h1 className="text-2xl font-semibold text-slate-950">{matter.title}</h1>
                <p className="mt-2 text-sm text-slate-600">
                  {matter.reference_number ?? "No reference"} · {matter.status}
                </p>
                <p className="mt-2 max-w-3xl text-sm leading-6 text-slate-600">
                  {matter.description ?? "No description has been recorded."}
                </p>
              </div>
              {canArchive(matter) && matter.status !== "archived" ? (
                <button
                  className="inline-flex items-center justify-center gap-2 rounded-md border border-slate-200 px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
                  onClick={() => void archiveCurrentMatter()}
                  type="button"
                >
                  <Archive className="h-4 w-4" aria-hidden="true" />
                  Archive
                </button>
              ) : null}
            </div>

            {canWrite(matter) && matter.status !== "archived" ? (
              <form className="flex flex-col gap-3 rounded-lg border border-slate-200 bg-white p-4 sm:flex-row" onSubmit={submitConversation}>
                <label className="flex-1 text-sm font-medium text-slate-700">
                  Conversation title
                  <input
                    className="mt-1 h-10 w-full rounded-md border border-slate-300 px-3"
                    onChange={(event) => setTitle(event.target.value)}
                    placeholder="Intake notes"
                    value={title}
                  />
                </label>
                <button className="inline-flex items-center justify-center gap-2 self-end rounded-md bg-slate-950 px-4 py-2 text-sm font-semibold text-white">
                  <MessageSquarePlus className="h-4 w-4" aria-hidden="true" />
                  New conversation
                </button>
              </form>
            ) : null}

            <section className="grid gap-3">
              <h2 className="text-lg font-semibold text-slate-950">Conversations</h2>
              {conversations.length === 0 ? (
                <p className="rounded-lg border border-slate-200 bg-white p-6 text-sm text-slate-500">
                  No conversations yet.
                </p>
              ) : null}
              {conversations.map((conversation) => (
                <article key={conversation.id} className="rounded-lg border border-slate-200 bg-white p-4">
                  <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                    <div>
                      <Link
                        className="font-semibold text-slate-950 hover:text-slate-700"
                        href={`/matters/${matterId}/conversations/${conversation.id}`}
                      >
                        {conversation.title ?? "Untitled conversation"}
                      </Link>
                      <p className="mt-1 text-sm text-slate-500">{conversation.status}</p>
                    </div>
                    {canWrite(matter) && conversation.status !== "archived" ? (
                      <button
                        className="rounded-md border border-slate-200 px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
                        onClick={() => void archiveSelectedConversation(conversation.id)}
                        type="button"
                      >
                        Archive
                      </button>
                    ) : null}
                  </div>
                </article>
              ))}
            </section>
          </>
        ) : null}
      </main>
    </AppShell>
  );
}
