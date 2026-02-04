"use client";

import { useState, useCallback, useEffect } from "react";
import { AppHeader } from "@/components/layout/AppHeader";
import { Breadcrumbs } from "@/components/ui/Breadcrumbs";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { Alert } from "@/components/ui/Alert";
import { graphql, ApiClientError } from "@/lib/api";
import { useTenant } from "@/context/TenantContext";

const TRANSACTIONS_QUERY = `
  query Transactions($limit: Int, $offset: Int, $type: String, $status: String) {
    transactions(limit: $limit, offset: $offset, type: $type, status: $status) {
      id
      type
      number
      date
      dueDate
      status
      currency
      totalAmount
      taxAmount
      workflowInstanceId
      createdAt
    }
  }
`;

type Transaction = {
  id: string;
  type: string;
  number: string;
  date: string;
  dueDate: string | null;
  status: string;
  currency: string;
  totalAmount: string;
  taxAmount: string;
  workflowInstanceId: string | null;
  createdAt: string;
};

export default function TransactionsPage() {
  const { tenantSlug } = useTenant();
  const [transactions, setTransactions] = useState<Transaction[] | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [typeFilter, setTypeFilter] = useState<string>("");

  const fetchTransactions = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await graphql<{ transactions: Transaction[] }>(
        TRANSACTIONS_QUERY,
        { limit: 100, offset: 0, type: typeFilter || undefined, status: undefined },
        tenantSlug
      );
      setTransactions(res?.transactions ?? []);
    } catch (e) {
      setError(e instanceof ApiClientError ? e.message : String(e));
      setTransactions(null);
    } finally {
      setLoading(false);
    }
  }, [tenantSlug, typeFilter]);

  useEffect(() => {
    fetchTransactions();
  }, [fetchTransactions]);

  return (
    <>
      <AppHeader title="Transactions" description="Orders, invoices, payments — unified documents" />
      <div className="flex-1 space-y-8 p-8">
        <Breadcrumbs items={[{ label: "Home", href: "/dashboard" }, { label: "Transactions" }]} />

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Transactions (GraphQL)</CardTitle>
            <p className="mt-1 text-sm text-slate-500">
              All transactions for the current organization. Filter by type (order, invoice, payment, etc.).
            </p>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex flex-wrap items-center gap-3">
              <select
                value={typeFilter}
                onChange={(e) => setTypeFilter(e.target.value)}
                className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-sm text-slate-700"
              >
                <option value="">All types</option>
                <option value="order">Order</option>
                <option value="invoice">Invoice</option>
                <option value="quote">Quote</option>
                <option value="payment">Payment</option>
                <option value="bill">Bill</option>
              </select>
              <Button variant="primary" size="sm" onClick={fetchTransactions} loading={loading}>
                Refresh
              </Button>
            </div>
            {error && <Alert variant="error">{error}</Alert>}
            {transactions?.length === 0 && !loading && (
              <p className="rounded-2xl border border-slate-200 bg-slate-50/50 px-6 py-8 text-center text-sm text-slate-600">
                No transactions. Create orders/invoices via API or Workflows.
              </p>
            )}
            {transactions && transactions.length > 0 && (
              <div className="overflow-x-auto rounded-2xl border border-slate-200/80 bg-slate-50/30">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-slate-200 bg-white/80 text-left text-slate-600">
                      <th className="px-5 py-4 font-semibold">Number</th>
                      <th className="px-5 py-4 font-semibold">Type</th>
                      <th className="px-5 py-4 font-semibold">Date</th>
                      <th className="px-5 py-4 font-semibold">Status</th>
                      <th className="px-5 py-4 font-semibold">Total</th>
                      <th className="px-5 py-4 font-semibold">Workflow</th>
                    </tr>
                  </thead>
                  <tbody>
                    {transactions.map((t) => (
                      <tr key={t.id} className="border-b border-slate-100/80 hover:bg-white/60 transition-colors last:border-0">
                        <td className="px-5 py-4 font-mono font-medium text-slate-900">{t.number}</td>
                        <td className="px-5 py-4"><Badge variant="neutral">{t.type}</Badge></td>
                        <td className="px-5 py-4 text-slate-600">{t.date}</td>
                        <td className="px-5 py-4"><Badge variant={t.status === "completed" ? "success" : "warning"}>{t.status}</Badge></td>
                        <td className="px-5 py-4 text-slate-900">{t.currency} {t.totalAmount}</td>
                        <td className="px-5 py-4 text-slate-500">{t.workflowInstanceId ? "Yes" : "—"}</td>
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
