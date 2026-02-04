# PP ERP — Complete Product Scope (Zoho-class, Better)

This document defines the full ERP product: public interface, app modules, and backend — so the system is intact from landing to backend.

---

## 1. Product positioning

- **Target:** SMEs (single industry to start).
- **Differentiator vs Zoho:** Workflow-first (one flow: Lead → Order → Invoice → Payment), unified data (no duplicate masters), AI-native (forecast, anomaly, recommendations), single UI (no app switching).
- **Delivery:** Public site (landing, login, signup) → App (dashboard + modules) → Backend (REST + GraphQL + workflow).

---

## 2. Public interface (unauthenticated)

| Route    | Purpose |
|----------|--------|
| `/`      | Landing: hero, value prop, CTA to Login / Sign up. |
| `/login` | Login form (email/password) → JWT → redirect to `/dashboard`. |
| `/signup`| Signup form → create tenant + user → redirect to `/dashboard`. |

- **Layout:** No sidebar; header with logo, Login, Sign up.
- **Backend:** `POST /api/v1/auth/login`, `POST /api/v1/auth/register` (JWT + optional tenant creation).

---

## 3. App (authenticated) — module map

| Module       | Route(s)              | Backend / Notes |
|-------------|------------------------|-----------------|
| **Dashboard** | `/dashboard`          | Health, DB status, quick stats (tenants, orders), quick actions. |
| **Parties**   | `/dashboard/parties`, `/dashboard/parties/[id]` | GraphQL `parties`, `party`. Customers, vendors, contacts (unified). |
| **Products**  | `/dashboard/products`, `/dashboard/products/[id]` | GraphQL `products`, `product`. SKU, pricing, type. |
| **Transactions** | `/dashboard/transactions`, `/dashboard/transactions/[id]` | GraphQL `transactions`, `transaction`. Orders, invoices, payments (filter by type). |
| **Orders**    | `/dashboard/orders` (alias or filter) | Same as transactions type=order. |
| **Invoices**  | `/dashboard/invoices` | Same as transactions type=invoice. |
| **Inventory**  | `/dashboard/inventory` | Stock, warehouses (REST/GraphQL when ready). Placeholder until API. |
| **Workflows**  | `/dashboard/workflows`, `/dashboard/workflows/[id]` | GraphQL `workflowDefinitions`, `workflowInstance`, mutations. Sales order → invoice flow. |
| **Finance**    | `/dashboard/finance`   | Accounts, payments (placeholder / stub). |
| **Organization** | `/dashboard/tenants` | Tenant list, current tenant (X-Tenant-Slug). |
| **Settings**   | `/dashboard/settings` | API URL, preferences, profile. |

- **Layout:** Sidebar (all modules) + top bar (tenant switcher, user menu). Same design system as today.
- **Auth:** Token in memory or cookie; `Authorization: Bearer <token>`; tenant header `X-Tenant-Slug` from tenant context.

---

## 4. Backend systems (already + additions)

| Area        | Status / addition |
|------------|--------------------|
| **API**    | REST `/api/v1/*`, GraphQL `/api/v1/graphql`. |
| **Auth**   | **Add:** `POST /api/v1/auth/register`, `POST /api/v1/auth/login` (JWT). Optional: refresh, logout. |
| **Tenant** | Middleware + header; tenant in context. **Add:** create tenant on register (optional). |
| **Domains**| Party, Product, Transaction, Workflow (def + instance + history). Inventory (stock), Finance (account, journal) — partial. |
| **Workflow** | Sales order workflow (draft → … → paid). GraphQL mutations `startWorkflow`, `fireTransition`. |
| **DB**     | PostgreSQL (Supabase). All tables per supabase_schema.sql. |
| **AI**     | Inventory: forecast, reorder, anomaly (REST). |

---

## 5. Data flow (intact)

1. **Public:** User visits `/` → Login/Sign up → backend auth → JWT.
2. **App:** User lands on `/dashboard` with token + tenant (from signup or switcher). All module pages use same API client (base URL + tenant header + Authorization).
3. **Backend:** Validates JWT (when implemented), resolves tenant from header, serves GraphQL/REST. Workflow mutations and queries use same tenant context.

---

## 6. File / route map (implementation reference)

```
frontend/
  app/
    page.tsx                    → / (landing)
    login/page.tsx              → /login
    signup/page.tsx             → /signup
    dashboard/
      layout.tsx                → sidebar + tenant provider
      page.tsx                  → /dashboard
      parties/page.tsx          → /dashboard/parties
      parties/[id]/page.tsx     → /dashboard/parties/[id]
      products/page.tsx
      products/[id]/page.tsx
      transactions/page.tsx
      transactions/[id]/page.tsx
      inventory/page.tsx
      workflows/page.tsx
      workflows/[id]/page.tsx
      finance/page.tsx
      tenants/page.tsx
      settings/page.tsx
backend/
  app/api/v1/rest/routes/
    auth.py                     → register, login (JWT)
```

---

## 7. Implementation order

1. **Scope + routing:** This doc; move app under `/dashboard`; add public routes.
2. **Public UI:** Landing, login, signup pages (forms only; auth wired when backend ready).
3. **Backend auth:** Register, login, JWT; optional tenant creation.
4. **Frontend auth:** AuthContext, token, protected routes; api client with Bearer token.
5. **App shell:** Full sidebar (all modules); placeholder pages; wire Parties, Products, Transactions, Workflows to GraphQL.
6. **Polish:** Dashboard stats, tenant switcher, user menu, error states.

This keeps the ERP model complete and intact from public interface through backend.
