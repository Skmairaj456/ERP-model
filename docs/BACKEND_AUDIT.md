# PP ERP — Backend Audit & Improvement Suggestions

This document audits the current backend and suggests **production-grade improvements** aligned with the ERP vision. No breaking changes are proposed unless explicitly called out.

---

## 1. Executive Summary

| Area | Status | Priority improvements |
|------|--------|------------------------|
| **Structure & layering** | Good | Keep; add mutations/repos when needed |
| **Config & env** | Good | Add validation for required prod vars |
| **Multi-tenancy** | Good | Add `/` to skip_paths for health-only calls; document demo mode |
| **GraphQL** | Good | Pass request into context; cap list limits; add mutations |
| **REST** | Good | Consistent error responses; optional request ID |
| **Workflow engine** | Solid | Expose fire_transition via GraphQL/REST |
| **DB & models** | Good | Add Alembic migrations; consider soft deletes |
| **Auth** | Missing | JWT + RBAC when moving to production |
| **Events** | Partial | Wire RabbitMQ when available; keep InMemory for dev |
| **Security** | Good base | Rate limiting; audit logging of mutations |
| **Observability** | Minimal | Request ID; structured logging; health deps |

---

## 2. What’s Working Well

- **Clean layout**: `api/v1` (graphql + rest), `application/workflow`, `domain/shared`, `infrastructure/db` and `events` are clear and aligned with the folder-structure proposal.
- **Config**: Pydantic Settings, env-based, `DEBUG=false` by default, CORS from env, `cors_origins_list` property.
- **Tenant isolation**: Middleware sets tenant from headers; context var used in resolvers and deps; `require_tenant` for tenant-scoped routes; demo mode when DB is down.
- **GraphQL**: Single schema, tenant-scoped queries, Strawberry types, DB-backed resolvers.
- **Workflow engine**: State machine, guards, actions, history, event emission; `get_entity_snapshot` and `get_allowed_events` support UI.
- **Domain enums**: Shared enums in `domain/shared/enums` used by models and workflow.
- **AI inventory**: Forecast, reorder, anomalies with tenant scope and REST routes.
- **Security baseline**: Security headers middleware, docs disabled when not debug, health and db-status endpoints.

---

## 3. Issues & Improvement Suggestions

### 3.1 High priority (correctness / security)

| # | Issue | Suggestion |
|---|--------|------------|
| 1 | **GraphQL context has no request** | `main.py` uses `context_getter=lambda: {"request": None}`. Resolvers cannot access HTTP request (e.g. for future auth). Pass the real request (and optional session) into GraphQL context so auth and tenant can be consistent. |
| 2 | **GraphQL list limits unbounded** | `get_parties`, `get_transactions`, `get_products` accept `limit` (default 50) with no maximum. A client can pass `limit=999999`. | Cap `limit` at a configurable max (e.g. 200) in resolvers or via Strawberry directive. |
| 3 | **No authentication** | All endpoints are effectively open; tenant is set by header only. | For production: add JWT validation middleware/dependency and RBAC; keep optional tenant header for resolution after identity is known. |
| 4 | **Secret key default** | `config.py` has `secret_key: str = "change-me-in-production-use-long-random-string"`. | In production, require `SECRET_KEY` from env and fail startup if missing or still default. |

### 3.2 Medium priority (production readiness)

| # | Issue | Suggestion |
|---|--------|------------|
| 5 | **No Alembic migrations** | `alembic/versions/` is empty; `init_db()` creates tables from models. | Add initial migration from current models so production uses versioned schema; run migrations in deployment instead of `create_all`. |
| 6 | **Tenant middleware opens DB session per request** | Middleware creates its own session to resolve tenant, then closes it. GraphQL/REST then open another session. | Acceptable for now; later consider resolving tenant once and reusing (e.g. in context) to avoid two connections per request. |
| 7 | **GraphQL uses new session per resolver** | Each resolver calls `get_async_session_factory()` and opens a new session. | Introduce a shared request-scoped session in GraphQL context (from context_getter) so one request = one session, better for transactions and consistency. |
| 8 | **REST error format** | Some routes raise `HTTPException` with `detail` string; no standard envelope. | Use a common exception handler and response schema (e.g. `{ "error": { "code", "message", "details" } }`) for consistency. |
| 9 | **Event bus not wired to RabbitMQ** | Only `InMemoryEventBus` is used. | When RabbitMQ is available, add a `RabbitMQEventBus` and choose via config; keep InMemory for local dev and tests. |
| 10 | **No rate limiting** | API has no rate limits. | Add rate limiting middleware (e.g. slowapi or custom) per tenant or per IP for production. |

### 3.3 Lower priority (consistency / observability / future-proofing)

| # | Issue | Suggestion |
|---|--------|------------|
| 11 | **Root path `/` not in tenant skip_paths** | Tenant middleware runs for `/`. It doesn’t break anything but `/` doesn’t need tenant. | Add `"/"` to `TenantResolutionMiddleware.skip_paths` so root is skipped (optional). |
| 12 | **No request ID** | Hard to trace a request across logs. | Add middleware that sets/generates `X-Request-ID` and logs it; optional response header. |
| 13 | **Structured logging** | `logging.basicConfig` with a single format. | For production, consider JSON structured logging (e.g. `structlog`) with request_id, tenant_id, and level. |
| 14 | **Soft deletes** | Vision/docs mention soft deletes; models don’t have `deleted_at`. | Add optional `SoftDeleteMixin` and use on key entities (party, product, transaction) when audit/compliance requires. |
| 15 | **Transaction.org_id FK to tenant** | `Transaction.org_id` references `tenant.id`. DATA_MODEL mentions optional “org” for group companies. | Document that “org” is currently same as tenant; if you introduce a separate `org` table later, add a migration. |
| 16 | **Workflow mutations not exposed** | `start_workflow` and `fire_transition` exist in application layer but are not exposed via GraphQL or REST. | Add GraphQL mutations (or REST endpoints) for “start workflow” and “fire transition” so the frontend can drive workflows. |
| 17 | **Health check doesn’t verify dependencies** | `/health` returns DB status but doesn’t check e.g. RabbitMQ. | When RabbitMQ is required, add optional health check for it; keep health fast and non-blocking. |

---

## 4. Recommended Order of Work

1. **Immediate (no breaking change)**  
   - Cap GraphQL list `limit` (e.g. max 200).  
   - Pass HTTP request (and optionally request-scoped DB session) into GraphQL context.  
   - Add `"/"` to tenant middleware skip_paths (optional).  
   - Validate `SECRET_KEY` in production at startup.

2. **Short term**  
   - Add initial Alembic migration from current models; document “no create_all in prod”.  
   - Add global exception handler and standard error response format for REST/GraphQL.  
   - Expose workflow mutations (start workflow, fire transition) via GraphQL or REST.

3. **Before production auth**  
   - Implement JWT validation and RBAC; plug into GraphQL context and REST deps.  
   - Add rate limiting and request ID middleware.  
   - Optional: structured logging and RabbitMQ event bus behind config.

4. **Later**  
   - Soft delete mixin and migration for selected entities.  
   - Health checks for RabbitMQ (and other critical deps) if needed.

---

## 5. Next Actionable Step

Implement the **immediate** items above:

1. **GraphQL context**: In `main.py`, change the GraphQL router to use a context_getter that receives the request (and optionally creates a request-scoped DB session) and pass both into context so resolvers can use the same session and, later, auth.
2. **List limit cap**: In `api/v1/graphql/queries.py`, cap `limit` at a constant (e.g. `MAX_PAGE_SIZE = 200`) for `get_parties`, `get_transactions`, and `get_products`.
3. **Config**: In `config.py`, add a validator or startup check: in non-debug mode, require `SECRET_KEY` and reject the default placeholder value.
4. **Skip path**: In `TenantResolutionMiddleware.skip_paths`, add `"/"` so the root path does not run tenant resolution.

After that, add the initial Alembic migration and the standard error handler, then proceed to workflow mutations and auth.
