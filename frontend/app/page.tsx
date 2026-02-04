"use client";

import Link from "next/link";
import { config } from "@/lib/env";

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-gradient-to-b from-slate-50 to-white">
      <header className="border-b border-slate-200/80 bg-white/80 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4">
          <div className="flex items-center gap-3">
            <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-600 text-lg font-bold text-white shadow-lg shadow-indigo-500/25">
              P
            </span>
            <span className="text-xl font-semibold text-slate-900">{config.appName}</span>
          </div>
          <nav className="flex items-center gap-4">
            <Link
              href="/login"
              className="rounded-lg px-4 py-2 text-sm font-medium text-slate-600 hover:bg-slate-100 hover:text-slate-900"
            >
              Log in
            </Link>
            <Link
              href="/signup"
              className="rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white shadow-lg shadow-indigo-500/25 transition hover:bg-indigo-700"
            >
              Sign up
            </Link>
          </nav>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-20">
        <section className="text-center">
          <h1 className="text-4xl font-bold tracking-tight text-slate-900 sm:text-5xl">
            Workflow-first ERP for modern SMEs
          </h1>
          <p className="mx-auto mt-6 max-w-2xl text-lg text-slate-600">
            One platform: parties, orders, invoices, inventory, and workflows in a single flow.
            No app switching — better than Zoho.
          </p>
          <div className="mt-10 flex flex-wrap items-center justify-center gap-4">
            <Link
              href="/signup"
              className="rounded-xl bg-indigo-600 px-6 py-3.5 text-base font-semibold text-white shadow-lg shadow-indigo-500/25 transition hover:bg-indigo-700"
            >
              Get started
            </Link>
            <Link
              href="/login"
              className="rounded-xl border border-slate-300 bg-white px-6 py-3.5 text-base font-semibold text-slate-700 shadow-sm transition hover:bg-slate-50"
            >
              Log in
            </Link>
          </div>
        </section>

        <section className="mt-24 grid gap-8 sm:grid-cols-2 lg:grid-cols-3">
          {[
            { title: "Unified data", desc: "One Party, one Transaction. Customers, vendors, and documents in a single graph." },
            { title: "Workflow-first", desc: "Lead → Order → Invoice → Payment in one flow. No jumping between apps." },
            { title: "AI-native", desc: "Demand forecast, reorder tips, and anomaly detection built in." },
          ].map((item) => (
            <div
              key={item.title}
              className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
            >
              <h3 className="text-lg font-semibold text-slate-900">{item.title}</h3>
              <p className="mt-2 text-sm text-slate-600">{item.desc}</p>
            </div>
          ))}
        </section>

        <footer className="mt-24 border-t border-slate-200 pt-8 text-center text-sm text-slate-500">
          {config.appName} — {config.appDescription}. Multi-tenant · GraphQL · Production-ready.
        </footer>
      </main>
    </div>
  );
}
