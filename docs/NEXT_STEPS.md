# PP ERP — Actionable Next Steps

## Immediate (to run the stack)

1. **Start infra**
   ```bash
   docker compose up -d
   ```
2. **Backend**
   ```bash
   cd backend
   py -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   # Optional: copy .env.example to .env and set DATABASE_URL
   uvicorn app.main:app --reload --port 8000
   ```
3. **Create DB tables** (first time)
   - Option A: App calls `init_db()` on startup (already in lifespan) — tables are created if they don’t exist.
   - Option B: Use Alembic: `alembic revision --autogenerate -m "initial"` then `alembic upgrade head`.

4. **Seed a tenant** (so GraphQL `tenants` returns data)
   - Add a small seed script or run SQL: `INSERT INTO tenant (id, slug, name, plan) VALUES (...)`.

---

## Module-by-module (product order)

### 1. Auth & tenant context
- Middleware or dependency: resolve JWT → user + `tenant_id`; set `tenant_context` and pass to GraphQL context.
- RBAC: roles and permissions table; check in resolvers or middleware.

### 2. Workflow: Sales Order
- Add workflow definition (e.g. `sales_order`) with states: draft → submitted → approved → invoiced.
- On “approve” transition: action that creates an Invoice transaction from the Order and links it.
- Expose `workflow_instance` and `allowed_events` in GraphQL; UI shows current state and buttons.

### 3. Events & audit
- Publish domain events (e.g. OrderApproved, InvoiceCreated) to RabbitMQ (or InMemoryEventBus for dev).
- Audit log: persist event type, entity, actor, timestamp; optionally stream to ClickHouse.

### 4. Frontend (Next.js)
- Single app; workflow-based screens (e.g. “Sales: Lead → Order → Invoice”).
- Role-aware: show only allowed transitions and screens.
- Call GraphQL from Next.js (Apollo or urql).

### 5. Industry template
- One vertical (e.g. Trading or Services): preset workflows, chart of accounts, report set.
- Plugin interface: register workflows, custom fields, reports without changing core.

### 6. AI layer
- Ingest events + snapshots into ClickHouse; run forecasting and anomaly detection.
- Expose insights and recommendations via GraphQL and workflow triggers.

---

## Design reminders

- **No app switching**: Everything is a flow; data is unified (Party, Transaction, Product, Workflow).
- **Plugin-safe**: Custom logic in plugins; core schema and code stay upgradeable.
- **Tenant isolation**: Every query/mutation scoped by `tenant_id`; enforce in middleware and resolvers.
