# PP ERP — Refined Folder Structure

This document proposes a **refined folder structure** for backend and frontend that aligns with the ERP vision: workflow-first, unified data model, no Zoho-style isolated apps, and production-grade Clean Architecture + DDD.

---

## 1. Design Principles

| Principle | Implication |
|-----------|------------|
| **Domain-oriented, not app-oriented** | Folders reflect core domains (Party, Product, Transaction, Workflow) — not "CRM app" or "Inventory app". |
| **Single source of truth** | One place for each entity (e.g. Party); APIs and workflows consume the same domain layer. |
| **Workflow-first** | Workflow engine and workflow-driven screens have first-class placement. |
| **Incremental evolution** | Proposals extend the current layout; we do not randomly restructure. Breaking changes are called out. |

---

## 2. Backend — Current vs Proposed

### 2.1 Current Structure (Summary)

```
backend/
├── alembic/
├── app/
│   ├── api/v1/
│   │   ├── graphql/          # schema.py, types.py, queries.py (flat)
│   │   └── rest/             # router.py
│   ├── application/workflow/ # workflow engine, definitions, guards, actions
│   ├── domain/shared/        # enums
│   ├── infrastructure/
│   │   ├── db/models/        # SQLAlchemy models (one file per entity)
│   │   └── events/           # bus
│   ├── ai/inventory/         # forecast, anomaly, reorder
│   ├── core/                 # deps, tenant
│   ├── middleware/
│   ├── config.py, constants.py, main.py
│   └── ...
```

### 2.2 Proposed Backend Structure (Refined)

```
backend/
├── alembic/
│   └── versions/
├── app/
│   ├── api/
│   │   └── v1/
│   │       ├── graphql/
│   │       │   ├── schema.py              # Unified schema (merge query/mutation)
│   │       │   ├── types.py               # Keep; split into types/ when >~500 lines
│   │       │   ├── queries.py             # Keep; split into queries/ by domain when needed
│   │       │   ├── mutations/             # NEW: mutations by domain (when we add mutations)
│   │       │   │   ├── __init__.py
│   │       │   │   ├── party.py
│   │       │   │   └── transaction.py
│   │       │   └── types/                 # OPTIONAL: types/party.py, types/transaction.py
│   │       └── rest/
│   │           ├── router.py              # Mounts domain routers
│   │           └── routes/                # NEW: REST by domain (optional, when routes grow)
│   │               ├── __init__.py
│   │               ├── tenant.py
│   │               └── party.py
│   ├── application/
│   │   ├── workflow/                       # UNCHANGED (engine, definitions, guards, actions)
│   │   ├── use_cases/                      # NEW (optional): orchestration per domain
│   │   │   ├── __init__.py
│   │   │   ├── party.py
│   │   │   └── transaction.py
│   │   └── services/                       # NEW (optional): shared app services
│   │       └── __init__.py
│   ├── domain/
│   │   ├── shared/                         # UNCHANGED (enums, value objects)
│   │   └── (domain modules later)         # e.g. domain/party/ when domain logic grows
│   ├── infrastructure/
│   │   ├── db/
│   │   │   ├── base.py, session.py
│   │   │   ├── models/                    # UNCHANGED (one file per entity)
│   │   │   └── repositories/              # NEW (optional): repository pattern
│   │   │       ├── __init__.py
│   │   │       ├── party.py
│   │   │       └── transaction.py
│   │   └── events/
│   ├── ai/
│   │   └── inventory/                      # UNCHANGED
│   ├── core/
│   ├── middleware/
│   ├── config.py, constants.py, main.py
│   └── ...
```

**Rationale**

- **GraphQL**: Keep a single unified schema and one `queries.py` until it becomes large; then split into `queries/party.py`, `queries/transaction.py`, etc., and merge in `schema.py`. Add `mutations/` when we add write operations.
- **REST**: Keep `router.py` that mounts routes; introduce `rest/routes/` only when we have many domain-specific REST endpoints.
- **Application**: Keep `application/workflow` as-is. Add `application/use_cases/` only when we have clear use-case orchestration (e.g. "CreateOrderWithLines") that spans domains.
- **Infrastructure**: Keep `db/models/` as the single place for SQLAlchemy. Add `repositories/` only when we want a clear repository abstraction (e.g. for testing or swapping storage).
- **No "apps"**: We do **not** add `app_crm/`, `app_inventory/`. Domains are reflected in subfolders under existing layers (api, application, domain, infrastructure).

### 2.3 Backend — What to Do Now (No Breaking Change)

- **Leave current layout as-is.** Do not move files yet.
- When adding **GraphQL mutations**, create `api/v1/graphql/mutations/` and register in `schema.py`.
- When **queries.py** exceeds ~400–500 lines, split into `api/v1/graphql/queries/party.py`, `queries/transaction.py`, etc., and import in `schema.py`.
- When adding **domain REST routes**, consider `rest/routes/party.py` and mount from `router.py`.

---

## 3. Frontend — Current vs Proposed

### 3.1 Current Structure (Summary)

```
frontend/
├── app/
│   ├── (dashboard)/
│   │   ├── layout.tsx, page.tsx, loading.tsx
│   │   ├── tenants/, settings/, erp-model/
│   │   └── ...
│   ├── error.tsx, layout.tsx, loading.tsx, not-found.tsx
│   └── globals.css
├── components/
│   ├── layout/     # AppSidebar, AppTopBar, AppHeader
│   └── ui/         # Button, Card, Badge, Input, etc.
├── context/        # TenantContext
├── lib/            # api, env
└── types/          # api
```

### 3.2 Proposed Frontend Structure (Refined)

```
frontend/
├── app/
│   ├── (dashboard)/
│   │   ├── layout.tsx, page.tsx, loading.tsx
│   │   ├── tenants/, settings/, erp-model/    # UNCHANGED
│   │   ├── workflows/                         # NEW: workflow-first entry
│   │   │   ├── page.tsx                       # List workflows / start flow
│   │   │   └── [id]/page.tsx                  # Run workflow instance
│   │   ├── party/                             # NEW: Party (customers, vendors, employees)
│   │   │   ├── page.tsx                       # List / filter parties
│   │   │   └── [id]/page.tsx                  # Party detail + roles
│   │   ├── product/                           # NEW: Products & SKUs
│   │   │   ├── page.tsx
│   │   │   └── [id]/page.tsx
│   │   ├── transaction/                       # NEW: Orders, invoices, payments
│   │   │   ├── page.tsx                       # List by type
│   │   │   └── [id]/page.tsx                  # Transaction detail + workflow state
│   │   └── inventory/                         # NEW (later): stock, movements
│   ├── (auth)/                                # NEW (later): login, callback
│   │   └── login/page.tsx
│   ├── error.tsx, layout.tsx, loading.tsx, not-found.tsx
│   └── globals.css
├── components/
│   ├── layout/                                # UNCHANGED
│   ├── ui/                                    # UNCHANGED
│   ├── workflow/                              # NEW: workflow-specific UI
│   │   ├── WorkflowStateBadge.tsx
│   │   ├── WorkflowTransitionButton.tsx
│   │   └── WorkflowTimeline.tsx
│   └── domain/                                # NEW (optional): domain-specific components
│       ├── party/
│       └── transaction/
├── context/
│   ├── TenantContext.tsx                      # UNCHANGED
│   └── WorkflowContext.tsx                    # NEW (when needed)
├── hooks/
│   ├── useTenant.ts                           # NEW: extract from context if needed
│   ├── useApi.ts                              # NEW (optional): wrap api + tenant
│   └── useWorkflow.ts                         # NEW: workflow state + transitions
├── lib/
│   ├── api.ts, env.ts                         # UNCHANGED
│   └── graphql.ts                             # NEW (optional): typed GraphQL client
├── types/
│   ├── api.ts                                 # UNCHANGED
│   ├── workflow.ts                            # NEW: workflow types
│   └── domain.ts                              # NEW (optional): party, transaction, product
└── public/
```

**Rationale**

- **Workflow-first**: `(dashboard)/workflows/` is the entry for "run a flow"; transaction and party screens show workflow state and actions.
- **Domain routes, not apps**: `party/`, `product/`, `transaction/` are **one section each** (list + detail). No separate "CRM" vs "Sales" app trees — same Party and Transaction entities everywhere.
- **Shared UI**: `components/ui/` and `components/layout/` stay global; `components/workflow/` holds workflow-specific pieces; `components/domain/` only when we have reusable domain components (e.g. PartyCard, TransactionLineTable).
- **Hooks**: `useTenant` (if extracted), `useWorkflow` for workflow-driven UI; `useApi` optional for consistent tenant + error handling.

### 3.3 Frontend — What to Do Now (Incremental)

- **Leave existing routes and components as-is.**
- Add **workflows** when the backend exposes workflow list/instance APIs: create `app/(dashboard)/workflows/page.tsx` and `workflows/[id]/page.tsx`, and add "Workflows" to the sidebar.
- Add **party** when GraphQL/REST for parties is ready for listing/detail: create `party/page.tsx` and `party/[id]/page.tsx`, and add "Party" (or "Contacts / Parties") to the sidebar.
- Add **product** and **transaction** routes similarly, driven by API readiness.
- Add `components/workflow/` and `hooks/useWorkflow.ts` when building workflow-driven screens.
- Add `(auth)/login` when implementing real auth (JWT, RBAC).

---

## 4. Alignment with Core Domains

| Domain | Backend | Frontend |
|--------|---------|----------|
| **Party** | `infrastructure/db/models/party.py`, GraphQL queries, (optional) `rest/routes/party.py` | `app/(dashboard)/party/`, (optional) `components/domain/party/` |
| **Product** | `infrastructure/db/models/product.py`, GraphQL queries | `app/(dashboard)/product/` |
| **Transaction** | `infrastructure/db/models/transaction.py`, GraphQL, workflow | `app/(dashboard)/transaction/`, workflow components |
| **Inventory** | `db/models` (stock, warehouse, movement), (future) REST/GraphQL | `app/(dashboard)/inventory/` (later) |
| **Finance** | `db/models` (account, journal_line, payment_allocation) | Settings / reports (later) |
| **HR** | (future) | (future) |
| **Workflow** | `application/workflow/`, workflow models | `app/(dashboard)/workflows/`, `components/workflow/`, `hooks/useWorkflow.ts` |
| **Audit** | `db/models` (audit mixin, workflow_history), events | Read-only views / logs (later) |

---

## 5. Incremental Migration Steps (Checklist)

1. **No immediate file moves.** Use this doc as the reference for where new code lives.
2. **Backend**: When adding mutations, create `api/v1/graphql/mutations/` and wire in `schema.py`.
3. **Backend**: When splitting GraphQL, add `api/v1/graphql/queries/` (and optionally `types/`) by domain.
4. **Frontend**: Add `workflows/` and `party/` route groups when APIs are ready; update sidebar.
5. **Frontend**: Add `components/workflow/` and `hooks/useWorkflow.ts` when building workflow UI.
6. **Both**: Add `(auth)` and auth hooks when implementing JWT/RBAC.

---

## 6. Next Actionable Step

**Immediate next step (from the brief):**  
After this proposal, the next task is **"3. Define the unified data model (tables + relations)"**.

- **Docs**: We already have `DATA_MODEL.md` and `supabase_schema.sql`. Next is to **reconcile** them into a single, authoritative data model (tables, relations, tenant, soft deletes, audit) and then **implement SQLAlchemy models** for any missing core entities and **create Alembic migrations** from the current DB state.
- **Code**: Ensure every core entity (Party, Product, Transaction, Workflow, Tenant, etc.) has a single SQLAlchemy model in `infrastructure/db/models/`, with no duplication. Then add Alembic migration(s) so the DB matches the unified model.

This keeps the repo **incremental** and **non-breaking** while aligning structure with the ERP vision.
