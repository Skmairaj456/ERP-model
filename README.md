# PP ERP — Workflow-first, AI-native ERP

A next-generation ERP for SMEs and startups: **workflow-first**, **unified data**, **AI-native**, and **plugin-safe**. Built to replace app-switching (Zoho-style) with flows that span Finance, CRM, Inventory, HR, and Projects.

---

## Vision

- **Workflow Engine > Module Switching** — Users follow flows (e.g. Lead → Quote → Order → Invoice → Payment), not separate apps.
- **Unified Business Graph** — Parties, transactions, inventory, and employees share one data model.
- **AI-driven insights** — Forecasting, anomaly detection, recommendations (not just dashboards).
- **Plugin-based customization** — No core hacks; industry templates and extensions as plugins.

---

## Architecture (High Level)

```
Frontend (Next.js)  →  GraphQL API  →  Workflow Engine + Domain Services
                                              ↓
                        PostgreSQL (unified data) + RabbitMQ (events)
                                              ↓
                        ClickHouse (analytics) + Neo4j (optional graph)
```

- **Backend**: FastAPI, GraphQL (Strawberry), async PostgreSQL (SQLAlchemy 2.0).
- **Data**: Tenant-scoped; Party, Transaction, Product, Workflow as core entities.
- **Workflow**: State machine per entity; transitions drive UI and cross-entity actions (e.g. Order approved → create Invoice).

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/DATA_MODEL.md](docs/DATA_MODEL.md), [docs/WORKFLOW_ENGINE.md](docs/WORKFLOW_ENGINE.md).  
**Better Zoho model**: [docs/BETTER_ERP_MODEL.md](docs/BETTER_ERP_MODEL.md) — how PP ERP improves on Zoho’s module structure (unified Party/Transaction/Product, workflow-first, GraphQL, AI-native).

---

## Repo Structure

```
PP ERP/
  docs/                    # Architecture, data model, workflow design
  backend/                 # FastAPI + GraphQL + workflow engine
    app/
      api/v1/graphql/      # Strawberry schema, types, queries
      api/v1/rest/         # REST routes (tenants, AI inventory)
      domain/              # Shared enums, value objects
      application/         # Use cases, workflow service
      infrastructure/      # DB (models, session), events (bus)
    scripts/
      check_db.py         # Verify DB connection (run from backend)
    alembic/               # Migrations
    requirements.txt
  frontend/                # Next.js dashboard (health, tenants, GraphQL, REST)
    app/
  docker-compose.yml       # PostgreSQL + RabbitMQ (dev)
  README.md
```

---

## Run the application (working out of the box)

The app works **with or without a database**: if the DB is unreachable (e.g. Supabase DNS), the backend runs in **demo mode** and returns demo tenant data so you can test the full stack.

### 1. Backend

```bash
cd backend
# Copy .env.example to .env and set DATABASE_URL (and DEBUG=true for local dev)
pip install -r requirements.txt

# Run API (from backend folder)
uvicorn app.main:app --reload --port 8000
```

For **local development**, set `DEBUG=true` in `backend/.env` to enable `/docs` and allow the frontend (e.g. localhost:3000) to call the API. For production, see [Production](#production) below.

- **Health**: http://localhost:8000/health  
- **API docs**: http://localhost:8000/docs  
- **GraphQL**: http://localhost:8000/api/v1/graphql  
- **DB status**: http://localhost:8000/api/v1/db-status  

### 2. Frontend

In a **second terminal**:

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:3000** in your browser.

**Production build** (optional):

```bash
cd frontend
npm run build
npm run start
```

The frontend includes:

- **Dashboard** — API health, DB status (connected vs demo mode), quick actions
- **Tenants** — GraphQL tenants list; REST “current tenant” with `X-Tenant-Slug` (use `acme` for demo when DB is down)
- **Sidebar** — Navigation and links to API docs / health
- **Error handling** — Error boundary, 404, loading and API error states

### 3. Database (optional)

- **Supabase**: set `DATABASE_URL` in `backend/.env` (see `backend/.env.example`). Run `py scripts/check_db.py` from `backend` to verify connection.
- **Local Postgres**: `docker compose up -d` then `DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/pp_erp` in `backend/.env`.

When the DB is connected, the same GraphQL and REST calls return real data from your tenant table.

---

## Production

For production deployment (env vars, CORS, security, health checks), see **[docs/PRODUCTION_DEPLOYMENT.md](docs/PRODUCTION_DEPLOYMENT.md)**.

**Backend (production):** Set `DEBUG=false`, `ENVIRONMENT=production`, `SECRET_KEY`, `CORS_ORIGINS`, and `DATABASE_URL` in `backend/.env`. Run with `uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4` (or behind a reverse proxy with HTTPS).

**Frontend (production):** Set `NEXT_PUBLIC_API_URL` to your API URL. Run `npm run build` and `npm run start`.

---

## Next Steps (Product Roadmap)

1. **Migrations** — Run `alembic upgrade head` after first autogenerate revision from current models.
2. **Tenant + Auth** — Middleware to set `tenant_id` and user from JWT; RBAC/ABAC.
3. **Workflow: Sales Order** — Implement "Sales Order" workflow (draft → submitted → approved → invoiced); wire "approve" action to create Invoice.
4. **Events** — Publish domain events (e.g. OrderApproved) to RabbitMQ; consume for audit and analytics.
5. **Frontend** — Next.js app: workflow-based UI, role-aware screens, first flow (Lead → Order → Invoice).
6. **Industry template** — One vertical (e.g. Trading or Services) as plugin/template.
7. **AI layer** — Forecasting and anomaly detection pipelines consuming events + ClickHouse.

---

## Constraints (Design Rules)

- **No Zoho/Odoo/SAP copy** — Original design; unified data and workflow-first.
- **No isolated apps** — All modules use the same Party, Transaction, Product, Workflow layer.
- **Production-grade only** — No toy examples; clean architecture, DDD, clear folder structure.

---

## License

Proprietary — PP ERP product.
