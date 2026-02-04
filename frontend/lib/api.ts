/**
 * API client — typed fetch wrapper with base URL and optional tenant header.
 */

import { config } from "./env";
import type { ApiError } from "@/types/api";

const BASE = config.apiUrl;
const TOKEN_KEY = "pp_erp_token";

export type RequestOptions = {
  tenantSlug?: string | null;
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  body?: unknown;
  headers?: Record<string, string>;
};

function getStoredToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.sessionStorage.getItem(TOKEN_KEY);
}

function getHeaders(tenantSlug?: string | null, extra?: Record<string, string>): HeadersInit {
  const h: Record<string, string> = {
    "Content-Type": "application/json",
    ...extra,
  };
  if (tenantSlug?.trim()) {
    h["X-Tenant-Slug"] = tenantSlug.trim();
  }
  const token = getStoredToken();
  if (token) {
    h["Authorization"] = `Bearer ${token}`;
  }
  return h;
}

export class ApiClientError extends Error {
  constructor(
    message: string,
    public status: number,
    public body?: unknown
  ) {
    super(message);
    this.name = "ApiClientError";
  }
}

export async function apiGet<T>(
  path: string,
  options: RequestOptions = {}
): Promise<T> {
  const { tenantSlug, headers: extra } = options;
  const res = await fetch(`${BASE}${path}`, {
    method: "GET",
    headers: getHeaders(tenantSlug, extra),
  });
  const text = await res.text();
  let data: T;
  try {
    data = text ? (JSON.parse(text) as T) : ({} as T);
  } catch {
    throw new ApiClientError(res.statusText || "Invalid JSON", res.status, text);
  }
  if (!res.ok) {
    const err = data as unknown as ApiError;
    throw new ApiClientError(
      err.detail ?? err.message ?? res.statusText,
      res.status,
      data
    );
  }
  return data;
}

export async function apiPost<T>(
  path: string,
  body: unknown,
  options: RequestOptions = {}
): Promise<T> {
  const { tenantSlug, headers: extra } = options;
  const res = await fetch(`${BASE}${path}`, {
    method: "POST",
    headers: getHeaders(tenantSlug, extra),
    body: JSON.stringify(body),
  });
  const text = await res.text();
  let data: T;
  try {
    data = text ? (JSON.parse(text) as T) : ({} as T);
  } catch {
    throw new ApiClientError(res.statusText || "Invalid JSON", res.status, text);
  }
  if (!res.ok) {
    const err = data as unknown as ApiError;
    throw new ApiClientError(
      err.detail ?? err.message ?? res.statusText,
      res.status,
      data
    );
  }
  return data;
}

export async function graphql<T>(
  query: string,
  variables?: Record<string, unknown>,
  tenantSlug?: string | null
): Promise<T> {
  const res = await apiPost<{ data?: T; errors?: Array<{ message: string }> }>(
    "/api/v1/graphql",
    { query, variables },
    { tenantSlug }
  );
  if (res.errors?.length) {
    throw new ApiClientError(
      res.errors.map((e) => e.message).join("; "),
      200,
      res
    );
  }
  return res.data as T;
}
