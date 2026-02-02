# How to Test the PP ERP Application

Follow these steps in order. Use a browser or a tool like **Postman**, **Insomnia**, or **curl**.

---

## 1. Prerequisites

- Backend running: `uvicorn app.main:app --reload --port 8000` from the `backend` folder.
- Optional: Set `DEBUG=true` in `backend/.env` to enable `/docs` and `/redoc`.

---

## 2. Tests That Work Without a Database

These work even if the DB connection failed at startup.

### 2.1 Root

- **URL:** http://127.0.0.1:8000/
- **Method:** GET
- **Expected:** JSON with `service`, `docs`, `health`, `graphql` links.

### 2.2 Health

- **URL:** http://127.0.0.1:8000/health
- **Method:** GET
- **Expected:** `{"status":"ok","service":"PP ERP"}`

### 2.3 API docs (if DEBUG=true)

- **URL:** http://127.0.0.1:8000/docs
- **Method:** GET
- **Expected:** Swagger UI with REST endpoints (tenants, AI inventory, etc.).

---

## 3. Tests That Need a Database

These require Supabase (or another Postgres) to be reachable and tables created. If you still see "DB init failed" at startup, fix the connection first (see earlier guidance), then restart so tables are created.

### 3.1 GraphQL: list tenants

- **URL:** http://127.0.0.1:8000/api/v1/graphql
- **Method:** POST
- **Headers:** `Content-Type: application/json`
- **Body (raw JSON):**
  ```json
  {
    "query": "query { tenants { id slug name plan } }"
  }
  ```
- **Expected:** `{"data":{"tenants":[...]}}`. If you haven’t inserted a tenant yet, `tenants` will be `[]`.

### 3.2 REST: current tenant (requires tenant header)

- **URL:** http://127.0.0.1:8000/api/v1/tenants/me
- **Method:** GET
- **Headers:** `X-Tenant-Slug: acme` (use a slug that exists in your DB)
- **Expected:** 200 with tenant JSON, or 403 with "Tenant required" if slug not found / no header.

### 3.3 REST: AI inventory forecast (requires tenant + product)

- **URL:** http://127.0.0.1:8000/api/v1/ai/inventory/forecast?product_id=**UUID**&horizon_days=30
- **Method:** GET
- **Headers:** `X-Tenant-Slug: acme`
- **Expected:** 200 with forecast points, or 403 if no tenant. Use a real `product_id` from your DB (UUID format).

---

## 4. Seed Data So You Have Something to Query

Until you have at least one **tenant** and optionally a **product**, GraphQL and tenant-scoped REST will return empty or 403.

### Option A: Insert tenant via Supabase Dashboard

1. Open your Supabase project → **Table Editor**.
2. Find the **tenant** table (after tables are created by the app).
3. Insert a row, e.g.:
   - **slug:** `acme`
   - **name:** `Acme Inc`
   - **plan:** `starter`
   - Leave **id**, **created_at**, **updated_at** as default/auto.

Then call:

- **GraphQL** `tenants { id slug name plan }` → you should see `acme`.
- **REST** GET `/api/v1/tenants/me` with header `X-Tenant-Slug: acme` → you should see that tenant.

### Option B: Seed script (if you add one)

You can add a small script that uses the same DB URL and inserts a tenant (and optionally a pipeline + product). Run it once: `py scripts/seed_tenant.py` (or similar). Then repeat the tests above.

---

## 5. Quick Checklist

| Step | What to do | Expected |
|------|------------|----------|
| 1 | GET http://127.0.0.1:8000/ | JSON with service and links |
| 2 | GET http://127.0.0.1:8000/health | `{"status":"ok",...}` |
| 3 | GET http://127.0.0.1:8000/docs (if DEBUG=true) | Swagger UI |
| 4 | POST http://127.0.0.1:8000/api/v1/graphql with `query { tenants { id slug name } }` | `{"data":{"tenants":[]}}` or list of tenants |
| 5 | Insert one tenant in DB (slug e.g. `acme`) | — |
| 6 | GET http://127.0.0.1:8000/api/v1/tenants/me with header `X-Tenant-Slug: acme` | 200 and tenant JSON |
| 7 | (Optional) Add a product in DB, then GET `/api/v1/ai/inventory/forecast?product_id=<uuid>` with tenant header | 200 and forecast JSON |

---

## 6. If the DB Connection Failed

- You’ll see "DB init failed" in the server log; steps 2.1–2.3 still work.
- Fix Supabase connection (internet, correct URI, project not paused), restart the app so `init_db()` runs and creates tables.
- Then run steps 4 and 5 (seed tenant, then test GraphQL and REST).
