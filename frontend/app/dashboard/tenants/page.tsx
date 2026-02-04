"use client";

import { useState, useCallback, useMemo } from "react";
import { AppHeader } from "@/components/layout/AppHeader";
import { Breadcrumbs } from "@/components/ui/Breadcrumbs";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { Badge } from "@/components/ui/Badge";
import { Alert } from "@/components/ui/Alert";
import { EmptyStateTenants } from "@/components/ui/EmptyState";
import { apiGet, graphql, ApiClientError } from "@/lib/api";
import { useTenant } from "@/context/TenantContext";
import type { Tenant, TenantMeResponse } from "@/types/api";

const TENANTS_QUERY = `
  query { tenants { id slug name plan } }
`;

export default function TenantsPage() {
  const { tenantSlug: contextSlug, setTenantSlug: setContextSlug } = useTenant();
  const [tenants, setTenants] = useState<Tenant[] | null>(null);
  const [tenantsLoading, setTenantsLoading] = useState(false);
  const [tenantsError, setTenantsError] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [tenantSlug, setTenantSlug] = useState(contextSlug ?? "acme");
  const [me, setMe] = useState<TenantMeResponse | null>(null);
  const [meLoading, setMeLoading] = useState(false);
  const [meError, setMeError] = useState<string | null>(null);

  const fetchTenants = useCallback(async () => {
    setTenantsLoading(true);
    setTenantsError(null);
    try {
      const res = await graphql<{ tenants: Tenant[] }>(TENANTS_QUERY);
      setTenants(res?.tenants ?? []);
    } catch (e) {
      setTenantsError(e instanceof ApiClientError ? e.message : String(e));
      setTenants(null);
    } finally {
      setTenantsLoading(false);
    }
  }, []);

  const fetchMe = useCallback(async () => {
    const slug = tenantSlug.trim();
    if (!slug) return;
    setMeLoading(true);
    setMeError(null);
    try {
      const data = await apiGet<TenantMeResponse>("/api/v1/tenants/me", {
        tenantSlug: slug,
      });
      setMe(data);
      setContextSlug(slug);
    } catch (e) {
      setMeError(e instanceof ApiClientError ? e.message : String(e));
      setMe(null);
    } finally {
      setMeLoading(false);
    }
  }, [tenantSlug, setContextSlug]);

  const filteredTenants = useMemo(() => {
    if (!tenants) return null;
    const q = searchQuery.trim().toLowerCase();
    if (!q) return tenants;
    return tenants.filter(
      (t) =>
        t.slug.toLowerCase().includes(q) ||
        t.name.toLowerCase().includes(q) ||
        t.plan.toLowerCase().includes(q)
    );
  }, [tenants, searchQuery]);

  const isMeDetail = me && "slug" in me && "name" in me;

  return (
    <>
      <AppHeader
        title="Tenants"
        description="List tenants (GraphQL) and load current tenant (REST)"
      />
      <div className="flex-1 space-y-8 p-8">
        <Breadcrumbs items={[{ label: "Home", href: "/dashboard" }, { label: "Tenants" }]} />

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Tenants (GraphQL)</CardTitle>
            <p className="mt-1 text-sm text-slate-500">
              Query all tenants from the API. Use the search to filter by slug, name, or plan.
            </p>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex flex-wrap items-center gap-3">
              <Input
                type="search"
                placeholder="Search by slug, name, plan…"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="max-w-xs"
                aria-label="Search tenants"
              />
              <Button
                variant="primary"
                size="sm"
                onClick={fetchTenants}
                loading={tenantsLoading}
              >
                Query tenants
              </Button>
            </div>
            {tenantsError && (
              <Alert variant="error">{tenantsError}</Alert>
            )}
            {tenants && tenants.length === 0 && (
              <EmptyStateTenants onRefresh={fetchTenants} />
            )}
            {filteredTenants && filteredTenants.length > 0 && (
              <div className="overflow-x-auto rounded-2xl border border-slate-200/80 bg-slate-50/30">
                <table className="w-full text-sm" role="grid">
                  <thead>
                    <tr className="border-b border-slate-200 bg-white/80 text-left text-slate-600">
                      <th className="px-5 py-4 font-semibold">Slug</th>
                      <th className="px-5 py-4 font-semibold">Name</th>
                      <th className="px-5 py-4 font-semibold">Plan</th>
                      <th className="px-5 py-4 font-semibold">ID</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filteredTenants.map((t) => (
                      <tr
                        key={t.id}
                        className="border-b border-slate-100/80 hover:bg-white/60 transition-colors last:border-0"
                      >
                        <td className="px-5 py-4">
                          <Badge variant="neutral">{t.slug}</Badge>
                        </td>
                        <td className="px-5 py-4 font-medium text-slate-900">{t.name}</td>
                        <td className="px-5 py-4 text-slate-600">{t.plan}</td>
                        <td className="px-5 py-4 font-mono text-xs text-slate-500">{t.id}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                {searchQuery.trim() && filteredTenants.length < (tenants?.length ?? 0) && (
                  <p className="px-4 py-2 text-xs text-slate-500">
                    Showing {filteredTenants.length} of {tenants?.length ?? 0} tenants
                  </p>
                )}
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Current tenant (REST)</CardTitle>
            <p className="mt-1 text-sm text-slate-500">
              Load the tenant for the given slug. Uses header <code className="rounded bg-slate-100 px-1">X-Tenant-Slug</code>.
              Use <strong>acme</strong> for demo when DB is not connected. Selecting a tenant updates the organization in the top bar.
            </p>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex flex-wrap items-end gap-3">
              <div className="min-w-[200px]">
                <label htmlFor="tenant-slug" className="mb-1 block text-xs font-medium text-slate-600">
                  Tenant slug
                </label>
                <Input
                  id="tenant-slug"
                  value={tenantSlug}
                  onChange={(e) => setTenantSlug(e.target.value)}
                  placeholder="acme"
                  className="max-w-xs"
                />
              </div>
              <Button variant="primary" size="md" onClick={fetchMe} loading={meLoading}>
                Load current tenant
              </Button>
            </div>
            {meError && <Alert variant="error">{meError}</Alert>}
            {me && isMeDetail && (
              <div className="rounded-2xl border border-slate-200/80 bg-slate-50/50 p-5">
                <p className="text-xs font-medium uppercase tracking-wider text-slate-500">
                  Current tenant
                </p>
                <dl className="mt-2 grid gap-2 text-sm sm:grid-cols-2">
                  <div>
                    <dt className="text-slate-500">Slug</dt>
                    <dd className="font-medium text-slate-900">{me.slug}</dd>
                  </div>
                  <div>
                    <dt className="text-slate-500">Name</dt>
                    <dd className="font-medium text-slate-900">{me.name}</dd>
                  </div>
                  <div>
                    <dt className="text-slate-500">Plan</dt>
                    <dd className="font-medium text-slate-900">{me.plan}</dd>
                  </div>
                  <div>
                    <dt className="text-slate-500">ID</dt>
                    <dd className="font-mono text-xs text-slate-700">{me.id}</dd>
                  </div>
                </dl>
              </div>
            )}
            {me && !isMeDetail && "detail" in me && (
              <Alert variant="warning">{me.detail}</Alert>
            )}
          </CardContent>
        </Card>
      </div>
    </>
  );
}
