"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { config } from "@/lib/env";

type NavItem = { href: string; label: string };
type NavGroup = { title: string; items: NavItem[] };

const navGroups: NavGroup[] = [
  { title: "Home", items: [{ href: "/dashboard", label: "Dashboard" }] },
  {
    title: "Sales & CRM",
    items: [
      { href: "/dashboard/parties", label: "Parties" },
      { href: "/dashboard/transactions", label: "Transactions" },
      { href: "/dashboard/workflows", label: "Workflows" },
    ],
  },
  {
    title: "Product & Inventory",
    items: [
      { href: "/dashboard/products", label: "Products" },
      { href: "/dashboard/inventory", label: "Inventory" },
    ],
  },
  {
    title: "Finance",
    items: [{ href: "/dashboard/finance", label: "Finance" }],
  },
  {
    title: "Organization",
    items: [
      { href: "/dashboard/tenants", label: "Tenants" },
      { href: "/dashboard/erp-model", label: "ERP Model" },
      { href: "/dashboard/settings", label: "Settings" }],
  },
];

const devLinks: NavItem[] = [
  { href: `${config.apiUrl}/docs`, label: "API docs" },
  { href: `${config.apiUrl}/health`, label: "Health" },
];

export function AppSidebar() {
  const pathname = usePathname();

  return (
    <aside className="flex w-64 flex-col bg-slate-900 text-slate-300">
      <div className="flex h-16 items-center gap-3 border-b border-slate-700/50 px-5">
        <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-500 text-sm font-bold text-white shadow-lg shadow-indigo-500/25">
          P
        </span>
        <span className="font-semibold text-white tracking-tight">{config.appName}</span>
      </div>
      <nav className="flex flex-1 flex-col gap-7 overflow-y-auto px-3 py-5" aria-label="Main">
        {navGroups.map((group) => (
          <div key={group.title}>
            <h3 className="mb-2 px-3 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
              {group.title}
            </h3>
            <ul className="space-y-0.5">
              {group.items.map(({ href, label }) => {
                const active = pathname === href || (href !== "/" && pathname.startsWith(href));
                return (
                  <li key={href}>
                    <Link
                      href={href}
                      className={`block rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
                        active
                          ? "bg-slate-800 text-white"
                          : "text-slate-400 hover:bg-slate-800/70 hover:text-slate-200"
                      }`}
                    >
                      {label}
                    </Link>
                  </li>
                );
              })}
            </ul>
          </div>
        ))}
        <div>
          <h3 className="mb-2 px-3 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
            Developer
          </h3>
          <ul className="space-y-0.5">
            {devLinks.map(({ href, label }) => (
              <li key={href}>
                <a
                  href={href}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="block rounded-lg px-3 py-2.5 text-sm font-medium text-slate-400 hover:bg-slate-800/70 hover:text-slate-200 transition-colors"
                >
                  {label}
                </a>
              </li>
            ))}
          </ul>
        </div>
      </nav>
      <div className="border-t border-slate-700/50 px-5 py-4 text-xs text-slate-500">
        Workflow-first ERP · v0.1
      </div>
    </aside>
  );
}
