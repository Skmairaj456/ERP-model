# PP ERP — Frontend

Production-ready Next.js frontend for PP ERP: workflow-first, AI-native ERP.  
UI patterns inspired by Zoho ERP: top bar (search, org switcher, user menu), grouped sidebar, dashboard KPIs, data tables with filters, breadcrumbs, settings.

## Stack

- **Next.js 16** (App Router)
- **TypeScript**
- **Tailwind CSS**
- **Client-side API** — typed fetch wrapper (`lib/api.ts`) with tenant header support

## Structure

```
app/
  (dashboard)/           # Route group: sidebar + top bar layout
    layout.tsx           # TenantProvider, AppSidebar, AppTopBar, main
    page.tsx             # Dashboard (stat cards, demo banner, quick actions)
    tenants/page.tsx     # Tenants (GraphQL table + search, REST current tenant)
    settings/page.tsx    # Settings (organization, API, preferences)
  layout.tsx             # Root layout
  error.tsx, not-found.tsx, loading.tsx
components/
  layout/                # AppSidebar (grouped nav), AppTopBar (search, org, user), AppHeader
  ui/                    # Button, Card, Badge, Input, Spinner, Alert, Skeleton, Dropdown, Breadcrumbs, EmptyState
context/
  TenantContext.tsx      # tenantSlug, setTenantSlug (org switcher + tenants page)
lib/
  api.ts                 # apiGet, apiPost, graphql, ApiClientError
  env.ts                 # getApiUrl, config
types/
  api.ts                 # Health, DbStatus, Tenant, GraphQLTenantsResponse, etc.
```

## Environment

Create `.env.local`:

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

- **Development**: Backend at `http://localhost:8000`
- **Production**: Set to your deployed API URL

## Scripts

| Command | Description |
|---------|-------------|
| `npm run dev` | Start dev server (http://localhost:3000) |
| `npm run build` | Production build |
| `npm run start` | Run production server |
| `npm run lint` | Run ESLint |

## Production build

```bash
npm install
npm run build
npm run start
```

Serves on port 3000 by default. Use a process manager (e.g. PM2) or platform (Vercel, Docker) for production deployment.

## Features

- **Top bar** — Global search placeholder, organization (tenant) switcher, user menu (Profile, Settings, Sign out)
- **Sidebar** — Zoho-style grouped nav: Home (Dashboard), Organization (Tenants), Settings, Developer (API docs, Health)
- **Dashboard** — Stat cards (API health, Database, Quick actions, Support), demo-mode banner, about
- **Tenants** — Breadcrumbs; GraphQL tenants table with search filter; REST “current tenant” with slug input; empty state; selecting tenant updates top-bar org
- **Settings** — Organization, API & connectivity, Preferences placeholder
- **Error handling** — Error boundary, 404, loading states, API error display
- **Accessibility** — Focus-visible styles, semantic HTML, ARIA where needed
