"use client";

import { useState, useEffect, useCallback } from "react";
import Link from "next/link";
import { AppHeader } from "@/components/layout/AppHeader";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Spinner } from "@/components/ui/Spinner";
import { Alert } from "@/components/ui/Alert";
import { apiGet } from "@/lib/api";
import { config } from "@/lib/env";
import type { Health, DbStatus } from "@/types/api";

export default function DashboardPage() {
  const [health, setHealth] = useState<Health | null>(null);
  const [dbStatus, setDbStatus] = useState<DbStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [demoBannerDismissed, setDemoBannerDismissed] = useState(false);

  const fetchStatus = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [h, d] = await Promise.all([
        apiGet<Health>("/health"),
        apiGet<DbStatus>("/api/v1/db-status"),
      ]);
      setHealth(h);
      setDbStatus(d);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
      setHealth(null);
      setDbStatus(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchStatus();
  }, [fetchStatus]);

  const showDemoBanner = dbStatus === null ? false : !dbStatus.connected && !demoBannerDismissed;

  return (
    <>
      <AppHeader title="Dashboard" description="Overview and system status" />
      <div className="flex-1 space-y-8 p-8">
        {showDemoBanner && (
          <Alert
            variant="warning"
            title="Demo mode"
            className="flex flex-wrap items-center justify-between gap-4"
          >
            <span>
              Database is not connected. You are seeing demo data. Connect your database (e.g. Supabase) to use real data.
            </span>
            <Button variant="ghost" size="sm" onClick={() => setDemoBannerDismissed(true)}>
              Dismiss
            </Button>
          </Alert>
        )}

        {error && (
          <Alert variant="error" title="Connection error">
            Backend at {config.apiUrl} could not be reached. Ensure the API is running.
            <Button variant="secondary" size="sm" className="mt-2" onClick={fetchStatus}>
              Retry
            </Button>
          </Alert>
        )}

        <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
          <Card className="border-l-4 border-l-indigo-500">
            <CardHeader className="pb-2">
              <CardTitle className="flex items-center justify-between text-sm font-medium text-slate-500">
                API health
                {loading ? (
                  <Spinner className="h-4 w-4" />
                ) : health?.status === "ok" ? (
                  <Badge variant="success">OK</Badge>
                ) : (
                  <Badge variant="error">Error</Badge>
                )}
              </CardTitle>
            </CardHeader>
            <CardContent>
              {loading ? (
                <p className="text-2xl font-bold text-slate-300">—</p>
              ) : health ? (
                <p className="text-2xl font-bold text-slate-900">{health.service}</p>
              ) : (
                <p className="text-2xl font-bold text-slate-400">—</p>
              )}
              <p className="mt-1 text-xs text-slate-500">Backend status</p>
            </CardContent>
          </Card>

          <Card className="border-l-4 border-l-emerald-500">
            <CardHeader className="pb-2">
              <CardTitle className="flex items-center justify-between text-sm font-medium text-slate-500">
                Database
                {!loading && dbStatus !== null && (
                  <Badge variant={dbStatus.connected ? "success" : "warning"}>
                    {dbStatus.connected ? "Connected" : "Demo"}
                  </Badge>
                )}
              </CardTitle>
            </CardHeader>
            <CardContent>
              {loading ? (
                <p className="text-2xl font-bold text-slate-300">—</p>
              ) : dbStatus?.connected ? (
                <p className="text-2xl font-bold text-slate-900">PostgreSQL</p>
              ) : (
                <p className="text-2xl font-bold text-slate-600">Demo data</p>
              )}
              <p className="mt-1 text-xs text-slate-500">Data source</p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-medium text-slate-500">Quick actions</CardTitle>
            </CardHeader>
            <CardContent className="flex flex-col gap-3">
              <Link href="/dashboard/tenants">
                <Button variant="primary" size="sm" className="w-full justify-center">
                  View tenants
                </Button>
              </Link>
              <a href={`${config.apiUrl}/docs`} target="_blank" rel="noopener noreferrer">
                <Button variant="secondary" size="sm" className="w-full justify-center">
                  API docs
                </Button>
              </a>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-medium text-slate-500">Support</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-sm text-slate-600">
                <Link href="/dashboard/settings" className="font-medium text-indigo-600 hover:text-indigo-700 hover:underline">
                  Settings
                </Link>{" "}
                · API URL, connectivity, preferences.
              </p>
            </CardContent>
          </Card>
        </div>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">About</CardTitle>
          </CardHeader>
          <CardContent className="text-sm text-slate-600">
            <p>
              {config.appName} — {config.appDescription}. Multi-tenant backend with GraphQL and REST.
              Use <strong>Tenants</strong> to list organizations and load the current tenant (X-Tenant-Slug).
            </p>
            <p className="mt-3 text-slate-500">
              API base: <code className="rounded-lg bg-slate-100 px-2 py-1 font-mono text-xs text-slate-700">{config.apiUrl}</code>
            </p>
          </CardContent>
        </Card>
      </div>
    </>
  );
}
