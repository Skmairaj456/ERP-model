"use client";

import { useState, useCallback, useEffect } from "react";
import Link from "next/link";
import { AppHeader } from "@/components/layout/AppHeader";
import { Breadcrumbs } from "@/components/ui/Breadcrumbs";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { Badge } from "@/components/ui/Badge";
import { Alert } from "@/components/ui/Alert";
import { graphql, ApiClientError } from "@/lib/api";
import { useTenant } from "@/context/TenantContext";

const PARTIES_QUERY = `
  query Parties($limit: Int, $offset: Int) {
    parties(limit: $limit, offset: $offset) {
      id
      tenantId
      type
      name
      legalName
      email
      phone
      gstin
      createdAt
    }
  }
`;

type Party = {
  id: string;
  tenantId: string;
  type: string;
  name: string;
  legalName: string | null;
  email: string | null;
  phone: string | null;
  gstin: string | null;
  createdAt: string;
};

export default function PartiesPage() {
  const { tenantSlug } = useTenant();
  const [parties, setParties] = useState<Party[] | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState("");

  const fetchParties = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await graphql<{ parties: Party[] }>(
        PARTIES_QUERY,
        { limit: 100, offset: 0 },
        tenantSlug
      );
      setParties(res?.parties ?? []);
    } catch (e) {
      setError(e instanceof ApiClientError ? e.message : String(e));
      setParties(null);
    } finally {
      setLoading(false);
    }
  }, [tenantSlug]);

  useEffect(() => {
    fetchParties();
  }, [fetchParties]);

  const filtered = parties?.filter(
    (p) =>
      !search.trim() ||
      p.name.toLowerCase().includes(search.toLowerCase()) ||
      (p.email?.toLowerCase().includes(search.toLowerCase()) ?? false) ||
      (p.legal_name?.toLowerCase().includes(search.toLowerCase()) ?? false)
  ) ?? [];

  return (
    <>
      <AppHeader title="Parties" description="Customers, vendors, contacts — unified" />
      <div className="flex-1 space-y-8 p-8">
        <Breadcrumbs items={[{ label: "Home", href: "/dashboard" }, { label: "Parties" }]} />

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Parties (GraphQL)</CardTitle>
            <p className="mt-1 text-sm text-slate-500">
              All parties for the current organization. Set tenant in the top bar.
            </p>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex flex-wrap items-center gap-3">
              <Input
                type="search"
                placeholder="Search by name, email…"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="max-w-xs"
              />
              <Button variant="primary" size="sm" onClick={fetchParties} loading={loading}>
                Refresh
              </Button>
            </div>
            {error && <Alert variant="error">{error}</Alert>}
            {filtered.length === 0 && !loading && (
              <p className="rounded-2xl border border-slate-200 bg-slate-50/50 px-6 py-8 text-center text-sm text-slate-600">
                No parties. Create tenants and data via API or GraphQL.
              </p>
            )}
            {filtered.length > 0 && (
              <div className="overflow-x-auto rounded-2xl border border-slate-200/80 bg-slate-50/30">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-slate-200 bg-white/80 text-left text-slate-600">
                      <th className="px-5 py-4 font-semibold">Name</th>
                      <th className="px-5 py-4 font-semibold">Type</th>
                      <th className="px-5 py-4 font-semibold">Email</th>
                      <th className="px-5 py-4 font-semibold">GSTIN</th>
                      <th className="px-5 py-4 font-semibold">ID</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filtered.map((p) => (
                      <tr key={p.id} className="border-b border-slate-100/80 hover:bg-white/60 transition-colors last:border-0">
                        <td className="px-5 py-4 font-medium text-slate-900">{p.name}</td>
                        <td className="px-5 py-4"><Badge variant="neutral">{p.type}</Badge></td>
                        <td className="px-5 py-4 text-slate-600">{p.email ?? "—"}</td>
                        <td className="px-5 py-4 text-slate-600">{p.gstin ?? "—"}</td>
                        <td className="px-5 py-4 font-mono text-xs text-slate-500">{p.id.slice(0, 8)}…</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </>
  );
}
