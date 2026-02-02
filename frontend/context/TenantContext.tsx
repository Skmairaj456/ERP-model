"use client";

import { createContext, useContext, useState, useCallback, type ReactNode } from "react";

const TenantContext = createContext<{
  tenantSlug: string | null;
  setTenantSlug: (slug: string | null) => void;
} | null>(null);

export function TenantProvider({ children }: { children: ReactNode }) {
  const [tenantSlug, setTenantSlugState] = useState<string | null>("acme");
  const setTenantSlug = useCallback((slug: string | null) => setTenantSlugState(slug), []);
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
