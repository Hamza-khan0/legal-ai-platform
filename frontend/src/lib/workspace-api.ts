import { env } from "@/lib/env";
import type { AuditEvent, Conversation, Matter, MatterStatus, Message, Result } from "@/lib/types";

async function authFetch<T>(
  path: string,
  token: string,
  init: RequestInit = {},
): Promise<Result<T>> {
  try {
    const response = await fetch(`${env.apiBaseUrl}${path}`, {
      ...init,
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
        ...init.headers,
      },
    });

    if (!response.ok) {
      const payload = (await response.json().catch(() => null)) as { detail?: string } | null;
      return { ok: false, error: payload?.detail ?? `Backend returned ${response.status}` };
    }

    if (response.status === 204) {
      return { ok: true, data: undefined as T };
    }

    return { ok: true, data: (await response.json()) as T };
  } catch {
    return { ok: false, error: "The backend is not reachable." };
  }
}

export type MatterListFilters = {
  status?: MatterStatus | "";
  jurisdiction_code?: string;
  matter_type?: string;
  search?: string;
};

function queryString(filters: Record<string, string | undefined>) {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(filters)) {
    if (value) {
      params.set(key, value);
    }
  }
  const value = params.toString();
  return value ? `?${value}` : "";
}

export function listMatters(token: string, filters: MatterListFilters = {}) {
  return authFetch<Matter[]>(
    `/api/v1/matters${queryString({
      status: filters.status || undefined,
      jurisdiction_code: filters.jurisdiction_code,
      matter_type: filters.matter_type,
      search: filters.search,
    })}`,
    token,
  );
}

export function createMatter(
  token: string,
  payload: {
    organization_id: string;
    title: string;
    reference_number?: string;
    description?: string;
    jurisdiction_code?: string;
    subjurisdiction_code?: string;
    matter_type?: string;
    client_name?: string;
  },
) {
  return authFetch<Matter>("/api/v1/matters", token, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getMatter(token: string, matterId: string) {
  return authFetch<Matter>(`/api/v1/matters/${matterId}`, token);
}

export function updateMatter(token: string, matterId: string, payload: Partial<Matter>) {
  return authFetch<Matter>(`/api/v1/matters/${matterId}`, token, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function archiveMatter(token: string, matterId: string) {
  return authFetch<void>(`/api/v1/matters/${matterId}`, token, { method: "DELETE" });
}

export function listConversations(token: string, matterId: string) {
  return authFetch<Conversation[]>(`/api/v1/matters/${matterId}/conversations`, token);
}

export function createConversation(token: string, matterId: string, payload: { title?: string }) {
  return authFetch<Conversation>(`/api/v1/matters/${matterId}/conversations`, token, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getConversation(token: string, conversationId: string) {
  return authFetch<Conversation>(`/api/v1/conversations/${conversationId}`, token);
}

export function updateConversation(
  token: string,
  conversationId: string,
  payload: { title?: string; status?: "active" | "archived" },
) {
  return authFetch<Conversation>(`/api/v1/conversations/${conversationId}`, token, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function archiveConversation(token: string, conversationId: string) {
  return authFetch<void>(`/api/v1/conversations/${conversationId}`, token, { method: "DELETE" });
}

export function listMessages(token: string, conversationId: string) {
  return authFetch<Message[]>(`/api/v1/conversations/${conversationId}/messages`, token);
}

export function createUserMessage(token: string, conversationId: string, content: string) {
  return authFetch<Message>(`/api/v1/conversations/${conversationId}/messages`, token, {
    method: "POST",
    body: JSON.stringify({ content, content_type: "text" }),
  });
}

export function listMatterAuditEvents(token: string, matterId: string) {
  return authFetch<AuditEvent[]>(`/api/v1/matters/${matterId}/audit-events`, token);
}
