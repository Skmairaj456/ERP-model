"use client";

import Link from "next/link";
import { AppHeader } from "@/components/layout/AppHeader";
import { Breadcrumbs } from "@/components/ui/Breadcrumbs";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";

export default function InventoryPage() {
  return (
    <>
      <AppHeader title="Inventory" description="Stock, warehouses, movements" />
      <div className="flex-1 space-y-8 p-8">
        <Breadcrumbs items={[{ label: "Home", href: "/dashboard" }, { label: "Inventory" }]} />

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Inventory</CardTitle>
            <p className="mt-1 text-sm text-slate-500">
              Stock levels, warehouses, and movements. Backend models (stock, warehouse, stock_movement) are in place; list and detail UI will be wired when REST/GraphQL endpoints are exposed.
            </p>
          </CardHeader>
          <CardContent>
            <div className="rounded-2xl border border-slate-200 bg-slate-50/50 px-6 py-10 text-center">
              <p className="text-sm text-slate-600">Inventory module coming next.</p>
              <p className="mt-2 text-xs text-slate-500">Use Products for catalog; stock and movements via API when ready.</p>
              <Link href="/dashboard/products" className="mt-4 inline-block">
                <Button variant="secondary" size="sm">View Products</Button>
              </Link>
            </div>
          </CardContent>
        </Card>
      </div>
    </>
  );
}
