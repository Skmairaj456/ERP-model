# PP ERP — Multi-Tenancy

## Overview

Every business entity is **tenant-scoped** via `tenant_id`. The current tenant is resolved per request and stored in a context var; all DB queries and resolvers use it to scope data.

---

## Tenant resolution

1. **Headers** (recommended)
   - `X-Tenant-Slug`: resolve tenant by `tenant.slug` (e.g. `acme`)
   - `X-Tenant-ID`: resolve tenant by UUID
2. **Config** (dev only)
   - `DEFAULT_TENANT_SLUG` or `DEFAULT_TENANT_ID`: used when no header is sent

**Middleware** runs first and resolves the tenant (one DB lookup), then sets `tenant_context` for the request. Paths like `/health`, `/docs`, `/redoc`, `/openapi.json` are skipped.

---

## Backend structure (multi-tenant)

```
app/
  core/
    tenant.py      # resolve_tenant(), set_tenant_context(), get_current_tenant_id()
    deps.py        # get_db(), get_tenant_from_request(), require_tenant()
  middleware/
    tenant_middleware.py   # TenantResolutionMiddleware
  api/v1/
    graphql/       # resolvers use get_tenant_id() from context
    rest/
      routes/
        tenants.py # GET /tenants/me, GET /tenants/{id} (tenant-scoped)
      router.py    # api_router
  infrastructure/db/
    session.py     # tenant_context ContextVar, set_tenant_id(), get_tenant_id()
    base.py        # TenantMixin on all business models
```

---

## Usage

### REST (tenant required)

- **GET /api/v1/tenants/me** — current tenant (from header). Returns 403 if no tenant.
- **GET /api/v1/tenants/{tenant_id}** — tenant by ID; caller must be in same tenant.

Send header on every request:

```http
X-Tenant-Slug: acme
```

or

```http
X-Tenant-ID: 550e8400-e29b-41d4-a716-446655440000
```

### GraphQL

- Middleware sets tenant context before the GraphQL handler runs.
- Resolvers call `get_tenant_id()` and filter by `tenant_id` (see `api/v1/graphql/queries.py`).
- No tenant header → `get_tenant_id()` is `None`; tenant-scoped queries can return empty or be restricted.

### Dependencies (FastAPI)

- **get_db()** — one async session per request; commit/rollback on exit.
- **get_tenant_from_request(request, session)** — resolve tenant from request, set context, return Tenant | None.
- **require_tenant(tenant)** — raise 403 if tenant is None. Use for tenant-mandatory routes.

---

## Conventions

- **All business tables** have `tenant_id` (non-null). System tables (e.g. `tenant`) do not.
- **Queries**: always filter by `tenant_id` when `get_tenant_id()` is set; optionally allow `None` for admin/super endpoints.
- **Create/update**: set `tenant_id` from context (never from client input).
- **Isolation**: no row-level access to other tenants; enforce in application layer and optionally with DB policies.

---

## Dev / single-tenant

Set in `.env`:

```env
DEFAULT_TENANT_SLUG=acme
# or
DEFAULT_TENANT_ID=550e8400-e29b-41d4-a716-446655440000
```

Then you can omit headers; the default tenant is used.
