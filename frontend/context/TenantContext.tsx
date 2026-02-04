"use client";

import { createContext, useContext, useState, useCallback, useEffect, type ReactNode } from "react";

const STORAGE_TENANT = "pp_erp_tenant";

function getStoredTenant(): string | null {
  if (typeof window === "undefined") return null;
  try {
    return window.sessionStorage.getItem(STORAGE_TENANT);
  } catch {
    return null;
  }
}

function setStoredTenant(slug: string | null) {
  if (typeof window === "undefined") return;
  try {
    if (slug) window.sessionStorage.setItem(STORAGE_TENANT, slug);
    else window.sessionStorage.removeItem(STORAGE_TENANT);
  } catch {}
}

const TenantContext = createContext<{
  tenantSlug: string | null;
  setTenantSlug: (slug: string | null) => void;
} | null>(null);

export function TenantProvider({ children }: { children: ReactNode }) {
  const [tenantSlug, setTenantSlugState] = useState<string | null>("acme");
  const setTenantSlug = useCallback((slug: string | null) => {
    setTenantSlugState(slug);
    setStoredTenant(slug);
  }, []);

  useEffect(() => {
    const stored = getStoredTenant();
    if (stored) setTenantSlugState(stored);
  }, []);

  return (
    <TenantContext.Provider value={{ tenantSlug, setTenantSlug }}>
      {children}
    </TenantContext.Provider>
  );
}

export function useTenant() {
  const ctx = useContext(TenantContext);
  if (!ctx) return { tenantSlug: null, setTenantSlug: () => {} };
  return ctx;
}
