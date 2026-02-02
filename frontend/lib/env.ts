/**
 * Environment configuration — production-safe.
 * In production, set NEXT_PUBLIC_API_URL to your backend URL.
 */
const API_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

// In production build, warn if still using localhost (common misconfiguration)
if (
  typeof window !== "undefined" &&
  process.env.NODE_ENV === "production" &&
  API_URL.includes("localhost")
) {
  console.warn(
    "[PP ERP] NEXT_PUBLIC_API_URL points to localhost. Set it to your production API URL."
  );
}

export function getApiUrl(): string {
  if (typeof window !== "undefined") {
    return (window as unknown as { __ENV_API_URL?: string }).__ENV_API_URL ?? API_URL;
  }
  return API_URL;
}

export const config = {
  apiUrl: API_URL,
  appName: "PP ERP",
  appDescription: "Workflow-first, AI-native ERP",
  isProduction: process.env.NODE_ENV === "production",
} as const;
