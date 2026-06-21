import { env } from "@/lib/env";
import type {
  AuthMe,
  Organization,
  OrganizationMember,
  Profile,
  Result,
} from "@/lib/types";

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

export function getCurrentUser(token: string) {
  return authFetch<AuthMe>("/api/v1/auth/me", token);
}

export function getProfile(token: string) {
  return authFetch<Profile>("/api/v1/profile", token);
}

export function updateProfile(token: string, payload: { full_name?: string; avatar_url?: string }) {
  return authFetch<Profile>("/api/v1/profile", token, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function listOrganizations(token: string) {
  return authFetch<Organization[]>("/api/v1/organizations", token);
}

export function createOrganization(token: string, payload: { name: string }) {
  return authFetch<Organization>("/api/v1/organizations", token, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function listMembers(token: string, organizationId: string) {
  return authFetch<OrganizationMember[]>(
    `/api/v1/organizations/${organizationId}/members`,
    token,
  );
}

export function addMember(
  token: string,
  organizationId: string,
  payload: { user_id: string; role: string },
) {
  return authFetch<OrganizationMember>(`/api/v1/organizations/${organizationId}/members`, token, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updateMember(
  token: string,
  organizationId: string,
  userId: string,
  payload: { role?: string; status?: string },
) {
  return authFetch<OrganizationMember>(
    `/api/v1/organizations/${organizationId}/members/${userId}`,
    token,
    {
      method: "PATCH",
      body: JSON.stringify(payload),
    },
  );
}

export function removeMember(token: string, organizationId: string, userId: string) {
  return authFetch<void>(`/api/v1/organizations/${organizationId}/members/${userId}`, token, {
    method: "DELETE",
  });
}
