"use client";

import Link from "next/link";
import { AppHeader } from "@/components/layout/AppHeader";
import { Breadcrumbs } from "@/components/ui/Breadcrumbs";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";

export default function FinancePage() {
  return (
    <>
      <AppHeader title="Finance" description="Accounts, ledger, payments" />
      <div className="flex-1 space-y-8 p-8">
        <Breadcrumbs items={[{ label: "Home", href: "/dashboard" }, { label: "Finance" }]} />

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Finance</CardTitle>
            <p className="mt-1 text-sm text-slate-500">
              Chart of accounts, journal entries, and payment allocation. Backend models (account, journal_line, payment_allocation) exist; list and ledger UI will be wired when endpoints are exposed.
            </p>
          </CardHeader>
          <CardContent>
            <div className="rounded-2xl border border-slate-200 bg-slate-50/50 px-6 py-10 text-center">
              <p className="text-sm text-slate-600">Finance module coming next.</p>
              <p className="mt-2 text-xs text-slate-500">Use Transactions for invoices and payments in the meantime.</p>
              <Link href="/dashboard/transactions" className="mt-4 inline-block">
                <Button variant="secondary" size="sm">View Transactions</Button>
              </Link>
            </div>
          </CardContent>
        </Card>
      </div>
    </>
  );
}
