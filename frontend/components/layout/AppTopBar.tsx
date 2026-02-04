"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Dropdown } from "@/components/ui/Dropdown";
import { useTenant } from "@/context/TenantContext";

export function AppTopBar() {
  const router = useRouter();
  const [searchQuery, setSearchQuery] = useState("");
  const { tenantSlug, setTenantSlug } = useTenant();

  const handleSignOut = () => {
    if (typeof window !== "undefined") {
      window.sessionStorage.removeItem("pp_erp_token");
      window.sessionStorage.removeItem("pp_erp_tenant");
    }
    setTenantSlug(null);
    router.push("/");
  };

  return (
    <header className="sticky top-0 z-40 flex h-16 items-center gap-4 border-b border-slate-200/80 bg-white/80 px-6 backdrop-blur-md">
      <div className="flex flex-1 items-center gap-3 max-w-md">
        <span className="text-slate-400" aria-hidden>
          <SearchIcon />
        </span>
        <input
          type="search"
          placeholder="Search…"
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          className="w-full rounded-xl border-0 bg-slate-100 py-2.5 pl-3 pr-4 text-sm text-slate-900 placeholder-slate-400 focus:bg-white focus:ring-2 focus:ring-indigo-500/20 focus:ring-offset-0"
          aria-label="Search"
        />
      </div>

      <div className="flex items-center gap-3">
        <span className="text-xs text-slate-500 hidden sm:inline font-medium">Organization</span>
        <Dropdown
          align="right"
          trigger={
            <span className="flex items-center gap-2 rounded-xl border border-slate-200 bg-slate-50 px-4 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-100 hover:border-slate-300 transition-colors cursor-pointer">
              {tenantSlug || "Select tenant"}
              <ChevronIcon />
            </span>
          }
          items={[
            { label: "acme (demo)", onClick: () => setTenantSlug("acme") },
            { label: "View all tenants", href: "/dashboard/tenants" },
          ]}
        />
      </div>

      <Dropdown
        align="right"
        trigger={
          <span className="flex h-10 w-10 items-center justify-center rounded-full bg-indigo-100 text-sm font-semibold text-indigo-700 ring-2 ring-white shadow-sm hover:bg-indigo-200 transition-colors cursor-pointer">
            U
          </span>
        }
        items={[
          { label: "Profile", href: "#" },
          { label: "Settings", href: "/dashboard/settings" },
          { divider: true },
          { label: "Sign out", onClick: handleSignOut },
        ]}
      />
    </header>
  );
}

function SearchIcon() {
  return (
    <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
    </svg>
  );
}

function ChevronIcon() {
  return (
    <svg className="h-4 w-4 text-slate-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
    </svg>
  );
}
