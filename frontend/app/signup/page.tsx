"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { config } from "@/lib/env";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { Alert } from "@/components/ui/Alert";
import { apiPost } from "@/lib/api";

export default function SignupPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [orgName, setOrgName] = useState("");
  const [orgSlug, setOrgSlug] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const res = await apiPost<{ access_token?: string; tenant_slug?: string }>(
        "/api/v1/auth/register",
        {
          email,
          password,
          org_name: orgName || "My Organization",
          org_slug: orgSlug || orgName?.toLowerCase().replace(/\s+/g, "-") || "my-org",
        },
        { headers: { "Content-Type": "application/json" } }
      );
      if (res?.access_token && typeof window !== "undefined") {
        window.sessionStorage.setItem("pp_erp_token", res.access_token);
        window.sessionStorage.setItem("pp_erp_tenant", res.tenant_slug || orgSlug || "my-org");
        router.push("/dashboard");
        router.refresh();
        return;
      }
    } catch (err) {
      const msg =
        err && typeof err === "object" && "message" in err
          ? String((err as Error).message)
          : "Sign up failed. Check that the API is running and the database is connected.";
      setError(msg);
    } finally {
      setLoading(false);
    }
    if (!error) {
      setError("Could not complete sign up. Please try again.");
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col justify-center px-4">
      <div className="mx-auto w-full max-w-sm">
        <div className="mb-8 flex justify-center">
          <Link href="/" className="flex items-center gap-2">
            <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-600 text-lg font-bold text-white">
              P
            </span>
            <span className="text-xl font-semibold text-slate-900">{config.appName}</span>
          </Link>
        </div>
        <div className="rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
          <h1 className="text-xl font-semibold text-slate-900">Sign up</h1>
          <p className="mt-1 text-sm text-slate-500">Create your organization</p>
          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <div>
              <label htmlFor="email" className="block text-sm font-medium text-slate-700">
                Email
              </label>
              <Input
                id="email"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="mt-1 w-full"
                placeholder="you@company.com"
                required
              />
            </div>
            <div>
              <label htmlFor="password" className="block text-sm font-medium text-slate-700">
                Password
              </label>
              <Input
                id="password"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="mt-1 w-full"
                required
              />
            </div>
            <div>
              <label htmlFor="orgName" className="block text-sm font-medium text-slate-700">
                Organization name
              </label>
              <Input
                id="orgName"
                type="text"
                value={orgName}
                onChange={(e) => {
                  setOrgName(e.target.value);
                  if (!orgSlug) setOrgSlug(e.target.value.toLowerCase().replace(/\s+/g, "-"));
                }}
                className="mt-1 w-full"
                placeholder="Acme Inc"
              />
            </div>
            <div>
              <label htmlFor="orgSlug" className="block text-sm font-medium text-slate-700">
                Organization slug (URL-friendly)
              </label>
              <Input
                id="orgSlug"
                type="text"
                value={orgSlug}
                onChange={(e) => setOrgSlug(e.target.value)}
                className="mt-1 w-full"
                placeholder="acme"
              />
            </div>
            {error && (
              <Alert variant="error" title="Error">
                {error}
              </Alert>
            )}
            <Button type="submit" variant="primary" className="w-full" disabled={loading}>
              {loading ? "Creating account…" : "Create account"}
            </Button>
          </form>
          <p className="mt-6 text-center text-sm text-slate-500">
            Already have an account?{" "}
            <Link href="/login" className="font-medium text-indigo-600 hover:text-indigo-700">
              Log in
            </Link>
          </p>
        </div>
        <p className="mt-6 text-center text-xs text-slate-400">
          <Link href="/">Back to home</Link>
        </p>
      </div>
    </div>
  );
}
