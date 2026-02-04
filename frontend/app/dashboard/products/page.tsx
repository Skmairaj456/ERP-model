"use client";

import { useState, useCallback, useEffect } from "react";
import { AppHeader } from "@/components/layout/AppHeader";
import { Breadcrumbs } from "@/components/ui/Breadcrumbs";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { Badge } from "@/components/ui/Badge";
import { Alert } from "@/components/ui/Alert";
import { graphql, ApiClientError } from "@/lib/api";
import { useTenant } from "@/context/TenantContext";

const PRODUCTS_QUERY = `
  query Products($limit: Int, $offset: Int) {
    products(limit: $limit, offset: $offset) {
      id
      sku
      name
      type
      unit
      defaultPrice
      taxCode
      createdAt
    }
  }
`;

type Product = {
  id: string;
  sku: string;
  name: string;
  type: string;
  unit: string;
  defaultPrice: string | null;
  taxCode: string | null;
  createdAt: string;
};

export default function ProductsPage() {
  const { tenantSlug } = useTenant();
  const [products, setProducts] = useState<Product[] | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState("");

  const fetchProducts = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await graphql<{ products: Product[] }>(
        PRODUCTS_QUERY,
        { limit: 100, offset: 0 },
        tenantSlug
      );
      setProducts(res?.products ?? []);
    } catch (e) {
      setError(e instanceof ApiClientError ? e.message : String(e));
      setProducts(null);
    } finally {
      setLoading(false);
    }
  }, [tenantSlug]);

  useEffect(() => {
    fetchProducts();
  }, [fetchProducts]);

  const filtered = products?.filter(
    (p) =>
      !search.trim() ||
      p.name.toLowerCase().includes(search.toLowerCase()) ||
      p.sku.toLowerCase().includes(search.toLowerCase())
  ) ?? [];

  return (
    <>
      <AppHeader title="Products" description="Products and services — SKU, pricing" />
      <div className="flex-1 space-y-8 p-8">
        <Breadcrumbs items={[{ label: "Home", href: "/dashboard" }, { label: "Products" }]} />

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Products (GraphQL)</CardTitle>
            <p className="mt-1 text-sm text-slate-500">
              All products for the current organization.
            </p>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex flex-wrap items-center gap-3">
              <Input
                type="search"
                placeholder="Search by name, SKU…"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="max-w-xs"
              />
              <Button variant="primary" size="sm" onClick={fetchProducts} loading={loading}>
                Refresh
              </Button>
            </div>
            {error && <Alert variant="error">{error}</Alert>}
            {filtered.length === 0 && !loading && (
              <p className="rounded-2xl border border-slate-200 bg-slate-50/50 px-6 py-8 text-center text-sm text-slate-600">
                No products. Create via API or GraphQL.
              </p>
            )}
            {filtered.length > 0 && (
              <div className="overflow-x-auto rounded-2xl border border-slate-200/80 bg-slate-50/30">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-slate-200 bg-white/80 text-left text-slate-600">
                      <th className="px-5 py-4 font-semibold">SKU</th>
                      <th className="px-5 py-4 font-semibold">Name</th>
                      <th className="px-5 py-4 font-semibold">Type</th>
                      <th className="px-5 py-4 font-semibold">Unit</th>
                      <th className="px-5 py-4 font-semibold">Price</th>
                      <th className="px-5 py-4 font-semibold">Tax</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filtered.map((p) => (
                      <tr key={p.id} className="border-b border-slate-100/80 hover:bg-white/60 transition-colors last:border-0">
                        <td className="px-5 py-4 font-mono text-slate-900">{p.sku}</td>
                        <td className="px-5 py-4 font-medium text-slate-900">{p.name}</td>
                        <td className="px-5 py-4"><Badge variant="neutral">{p.type}</Badge></td>
                        <td className="px-5 py-4 text-slate-600">{p.unit}</td>
                        <td className="px-5 py-4 text-slate-600">{p.defaultPrice ?? "—"}</td>
                        <td className="px-5 py-4 text-slate-600">{p.taxCode ?? "—"}</td>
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
