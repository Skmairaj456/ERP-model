"use client";

import Link from "next/link";
import { AppHeader } from "@/components/layout/AppHeader";
import { Breadcrumbs } from "@/components/ui/Breadcrumbs";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";

const productAreas = [
  { area: "Home / Dashboard", backedBy: "Health, DB status, tenant" },
  { area: "Organization", backedBy: "tenant" },
  { area: "Parties", backedBy: "party, party_role (customers, vendors, contacts, employees)" },
  { area: "Sales", backedBy: "lead, deal, pipeline, activity, transaction (quote, order, invoice, payment), payment_allocation" },
  { area: "Purchases", backedBy: "party, transaction (purchase_order, bill, payment)" },
  { area: "Inventory", backedBy: "product, warehouse, stock, stock_movement" },
  { area: "Workflows", backedBy: "workflow_definition, workflow_instance" },
  { area: "Finance", backedBy: "account, journal_line, transaction" },
  { area: "AI & Insights", backedBy: "AI inventory service + GraphQL" },
  { area: "Settings", backedBy: "tenant, config" },
];

const comparison = [
  { aspect: "Structure", zoho: "Many modules, many apps", pp: "One platform, one graph" },
  { aspect: "Customer / vendor", zoho: "CRM customer vs Books contact", pp: "Single Party with roles" },
  { aspect: "Documents", zoho: "Quote, Order, Invoice in different places", pp: "Single Transaction with type + chaining" },
  { aspect: "Flow", zoho: "Switch between CRM, Books, Inventory", pp: "Workflow-first: Lead → Order → Invoice" },
  { aspect: "API", zoho: "10k/query, 2 relations, 50 columns, bulk limits", pp: "GraphQL: flexible shape, no arbitrary limits" },
  { aspect: "Customization", zoho: "Custom modules per module", pp: "Plugins + metadata; core upgradeable" },
  { aspect: "AI", zoho: "Separate analytics / BI", pp: "AI-native: forecast, reorder, anomaly in core" },
  { aspect: "Multi-tenant", zoho: "Yes", pp: "tenant_id on every entity from day one" },
];

export default function ERPModelPage() {
  return (
    <>
      <AppHeader
        title="ERP Model"
        description="A better version of the Zoho ERP model — unified, workflow-first"
      />
      <div className="flex-1 space-y-8 p-8">
        <Breadcrumbs items={[{ label: "Home", href: "/dashboard" }, { label: "ERP Model" }]} />

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Why a better Zoho model?</CardTitle>
          </CardHeader>
          <CardContent className="text-sm text-slate-600">
            <p>
              PP ERP is <strong>one platform</strong> with a single data model (Party, Transaction, Product, Workflow).
              Zoho ERP has many modules and apps; users switch between CRM, Books, Inventory. We replace that with
              <strong> workflow-first flows</strong> (e.g. Lead → Quote → Order → Invoice → Payment) and a
              <strong> unified Business Graph</strong> (GraphQL, no 10k/2-relation limits). See{" "}
              <code className="rounded bg-slate-100 px-1">docs/BETTER_ERP_MODEL.md</code> for the full blueprint.
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">PP ERP product areas</CardTitle>
            <p className="mt-1 text-sm text-slate-500">
              Navigation is by product area; under the hood every area uses the same Party, Transaction, Product, and Workflow model.
            </p>
          </CardHeader>
          <CardContent>
            <div className="overflow-x-auto rounded-2xl border border-slate-200/80 bg-slate-50/30">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-slate-200 bg-white/80 text-left text-slate-600">
                    <th className="px-5 py-4 font-semibold">Product area</th>
                    <th className="px-5 py-4 font-semibold">Backed by</th>
                  </tr>
                </thead>
                <tbody>
                  {productAreas.map((row) => (
                    <tr key={row.area} className="border-b border-slate-100/80 hover:bg-white/60 transition-colors last:border-0">
                      <td className="px-5 py-4 font-medium text-slate-900">{row.area}</td>
                      <td className="px-5 py-4 text-slate-600 font-mono text-xs">{row.backedBy}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Zoho vs PP ERP</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="overflow-x-auto rounded-2xl border border-slate-200/80 bg-slate-50/30">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-slate-200 bg-white/80 text-left text-slate-600">
                    <th className="px-5 py-4 font-semibold">Aspect</th>
                    <th className="px-5 py-4 font-semibold">Zoho ERP</th>
                    <th className="px-5 py-4 font-semibold">PP ERP (better model)</th>
                  </tr>
                </thead>
                <tbody>
                  {comparison.map((row) => (
                    <tr key={row.aspect} className="border-b border-slate-100/80 hover:bg-white/60 transition-colors last:border-0">
                      <td className="px-5 py-4 font-medium text-slate-900">{row.aspect}</td>
                      <td className="px-5 py-4 text-slate-600">{row.zoho}</td>
                      <td className="px-5 py-4 text-slate-900">
                        <Badge variant="success" className="font-normal">Better</Badge> {row.pp}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Principles</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2 text-sm text-slate-600">
            <p><strong>Workflow-first</strong> — One flow (Lead → Order → Invoice). No app switching.</p>
            <p><strong>Single source of truth</strong> — One Party, one Transaction shape, one Product.</p>
            <p><strong>Unified Business Graph</strong> — One GraphQL API; no arbitrary record/relation limits.</p>
            <p><strong>Document chaining</strong> — Order → Invoice via source_transaction_id; Payment → Invoices via allocation.</p>
            <p><strong>AI-native</strong> — Forecasting, reorder, anomaly detection in core.</p>
            <p><strong>Plugin-safe</strong> — Custom fields and workflows in plugins; core stays upgradeable.</p>
          </CardContent>
        </Card>

        <p className="text-center text-sm text-slate-500">
          Full blueprint: <code className="rounded bg-slate-100 px-1">docs/BETTER_ERP_MODEL.md</code> in the repo.
        </p>
      </div>
    </>
  );
}
