import { env } from "@/lib/env";
import type { HealthResponse, ReadinessResponse, Result } from "@/lib/types";

async function fetchJson<T>(path: string): Promise<Result<T>> {
  const baseUrl = typeof window === "undefined" ? env.apiInternalBaseUrl : env.apiBaseUrl;

  try {
    const response = await fetch(`${baseUrl}${path}`, {
      cache: "no-store",
      headers: { Accept: "application/json" },
    });

    if (!response.ok) {
      return { ok: false, error: `Backend returned ${response.status}` };
    }

    return { ok: true, data: (await response.json()) as T };
  } catch {
    return {
      ok: false,
      error: "The backend is not reachable at the configured API base URL.",
    };
  }
}

export function getBackendHealth(): Promise<Result<HealthResponse>> {
  return fetchJson<HealthResponse>("/api/v1/health");
}

export function getBackendReadiness(): Promise<Result<ReadinessResponse>> {
  return fetchJson<ReadinessResponse>("/api/v1/health/ready");
}
