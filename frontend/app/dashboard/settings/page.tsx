"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { AppHeader } from "@/components/layout/AppHeader";
import { Breadcrumbs } from "@/components/ui/Breadcrumbs";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { apiGet } from "@/lib/api";
import { config } from "@/lib/env";
import type { Health, DbStatus } from "@/types/api";

export default function SettingsPage() {
  const [health, setHealth] = useState<Health | null>(null);
  const [dbStatus, setDbStatus] = useState<DbStatus | null>(null);

  useEffect(() => {
    Promise.all([
      apiGet<Health>("/health").catch(() => null),
      apiGet<DbStatus>("/api/v1/db-status").catch(() => null),
    ]).then(([h, d]) => {
      setHealth(h ?? null);
      setDbStatus(d ?? null);
    });
  }, []);

  return (
    <>
      <AppHeader title="Settings" description="Organization and application settings" />
      <div className="flex-1 space-y-8 p-8">
        <Breadcrumbs items={[{ label: "Home", href: "/dashboard" }, { label: "Settings" }]} />

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Organization</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4 text-sm text-slate-600">
            <p>
              Multi-tenant organization is identified by <strong>tenant slug</strong> (e.g. <code className="rounded bg-slate-100 px-1">acme</code>).
              Change organization from the top bar switcher or manage tenants from the{" "}
              <Link href="/dashboard/tenants" className="font-medium text-slate-900 underline hover:no-underline">
                Tenants
              </Link>{" "}
              page.
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center justify-between text-base">
              API &amp; connectivity
              {dbStatus !== null && (
                <Badge variant={dbStatus.connected ? "success" : "warning"}>
                  {dbStatus.connected ? "Connected" : "Demo mode"}
                </Badge>
              )}
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            <dl className="grid gap-2 sm:grid-cols-2">
              <div>
                <dt className="text-slate-500">API base URL</dt>
                <dd className="font-mono text-slate-900">{config.apiUrl}</dd>
              </div>
              <div>
                <dt className="text-slate-500">Health</dt>
                <dd>{health?.status ?? "—"}</dd>
              </div>
            </dl>
            <p className="text-slate-500">
              Set <code className="rounded bg-slate-100 px-1">NEXT_PUBLIC_API_URL</code> in <code className="rounded bg-slate-100 px-1">.env.local</code> to point to your backend.
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Preferences</CardTitle>
          </CardHeader>
          <CardContent className="text-sm text-slate-500">
            User preferences and display options will be available here.
          </CardContent>
        </Card>
      </div>
    </>
  );
}
