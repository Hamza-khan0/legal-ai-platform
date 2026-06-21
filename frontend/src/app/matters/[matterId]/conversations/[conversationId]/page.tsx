"use client";

import { Archive, Send } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

import { AppShell } from "@/components/layout/app-shell";
import { createSupabaseBrowserClient } from "@/lib/supabase-client";
import type { Conversation, Matter, Message } from "@/lib/types";
import {
  archiveConversation,
  createUserMessage,
  getConversation,
  getMatter,
  listMessages,
  updateConversation,
} from "@/lib/workspace-api";

function canWrite(matter: Matter | null) {
  return ["owner", "admin", "lawyer"].includes(matter?.current_user_role ?? "");
}

export default function ConversationPage() {
  const params = useParams<{ matterId: string; conversationId: string }>();
  const matterId = params.matterId;
  const conversationId = params.conversationId;
  const [matter, setMatter] = useState<Matter | null>(null);
  const [conversation, setConversation] = useState<Conversation | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");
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
    const [matterResult, conversationResult, messageResult] = await Promise.all([
      getMatter(token, matterId),
      getConversation(token, conversationId),
      listMessages(token, conversationId),
    ]);
    if (matterResult.ok) {
      setMatter(matterResult.data);
    } else {
      setError(matterResult.error);
    }
    if (conversationResult.ok) {
      setConversation(conversationResult.data);
      setTitle(conversationResult.data.title ?? "");
    } else {
      setError(conversationResult.error);
    }
    if (messageResult.ok) {
      setMessages(messageResult.data);
    } else {
      setError(messageResult.error);
    }
    setIsLoading(false);
  }, [conversationId, getToken, matterId]);

  useEffect(() => {
    async function run() {
      await load();
    }

    void run();
  }, [load]);

  async function rename(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const token = await getToken();
    if (!token) {
      setError("Session unavailable");
      return;
    }
    const result = await updateConversation(token, conversationId, { title });
    if (result.ok) {
      setConversation(result.data);
    } else {
      setError(result.error);
    }
  }

  async function archiveCurrentConversation() {
    const token = await getToken();
    if (!token) {
      setError("Session unavailable");
      return;
    }
    const result = await archiveConversation(token, conversationId);
    if (result.ok) {
      setConversation((current) => (current ? { ...current, status: "archived" } : current));
    } else {
      setError(result.error);
    }
  }

  async function submitMessage(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmed = content.trim();
    if (!trimmed) {
      return;
    }
    const token = await getToken();
    if (!token) {
      setError("Session unavailable");
      return;
    }
    const result = await createUserMessage(token, conversationId, trimmed);
    if (result.ok) {
      setContent("");
      setMessages((current) => [...current, result.data]);
    } else {
      setError(result.error);
    }
  }

  return (
    <AppShell>
      <main className="mx-auto flex w-full max-w-5xl flex-1 flex-col gap-6 px-4 py-8 md:px-6">
        <Link className="text-sm font-medium text-slate-600 hover:text-slate-950" href={`/matters/${matterId}`}>
          Back to matter
        </Link>
        {isLoading ? <p className="text-sm text-slate-500">Loading conversation...</p> : null}
        {error ? <p className="rounded-md border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700">{error}</p> : null}

        {conversation ? (
          <section className="flex flex-col gap-4">
            <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <h1 className="text-2xl font-semibold text-slate-950">
                  {conversation.title ?? "Untitled conversation"}
                </h1>
                <p className="mt-1 text-sm text-slate-500">{conversation.status}</p>
              </div>
              {canWrite(matter) && conversation.status !== "archived" ? (
                <button
                  className="inline-flex items-center justify-center gap-2 rounded-md border border-slate-200 px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
                  onClick={() => void archiveCurrentConversation()}
                  type="button"
                >
                  <Archive className="h-4 w-4" aria-hidden="true" />
                  Archive
                </button>
              ) : null}
            </div>

            {canWrite(matter) && conversation.status !== "archived" ? (
              <form className="flex flex-col gap-3 rounded-lg border border-slate-200 bg-white p-4 sm:flex-row" onSubmit={rename}>
                <label className="flex-1 text-sm font-medium text-slate-700">
                  Rename conversation
                  <input
                    className="mt-1 h-10 w-full rounded-md border border-slate-300 px-3"
                    onChange={(event) => setTitle(event.target.value)}
                    value={title}
                  />
                </label>
                <button className="self-end rounded-md bg-slate-950 px-4 py-2 text-sm font-semibold text-white">
                  Save
                </button>
              </form>
            ) : null}

            <div className="flex min-h-80 flex-col gap-3 rounded-lg border border-slate-200 bg-white p-4">
              {messages.length === 0 ? (
                <p className="m-auto text-sm text-slate-500">No messages yet.</p>
              ) : null}
              {messages.map((message) => (
                <article key={message.id} className="max-w-3xl rounded-lg bg-slate-100 px-4 py-3">
                  <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                    {message.role} · #{message.sequence_number}
                  </p>
                  <p className="mt-2 whitespace-pre-wrap text-sm leading-6 text-slate-800">
                    {message.content}
                  </p>
                </article>
              ))}
            </div>

            {canWrite(matter) && conversation.status !== "archived" ? (
              <form className="flex gap-3 rounded-lg border border-slate-200 bg-white p-3" onSubmit={submitMessage}>
                <textarea
                  className="min-h-20 flex-1 resize-none rounded-md border border-slate-300 px-3 py-2 text-sm"
                  onChange={(event) => setContent(event.target.value)}
                  placeholder="Save a user message to this conversation"
                  value={content}
                />
                <button
                  aria-label="Send message"
                  className="flex h-10 w-10 items-center justify-center self-end rounded-md bg-slate-950 text-white"
                  type="submit"
                >
                  <Send className="h-4 w-4" aria-hidden="true" />
                </button>
              </form>
            ) : null}
          </section>
        ) : null}
      </main>
    </AppShell>
  );
}
