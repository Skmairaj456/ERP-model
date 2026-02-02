# What to Fill Manually & What to Do

## 1. Fields: Manual vs System

**System-set** = Backend sets these (tenant from header, IDs, timestamps, computed totals, workflow state).  
**You fill** = User or API must provide these when creating/updating.

---

### Tenant (setup, usually once)

| Field    | Who fills | Notes |
|----------|-----------|--------|
| slug     | **You**   | Unique, e.g. `acme`. Used in header `X-Tenant-Slug`. |
| name     | **You**   | Display name. |
| plan     | **You**   | e.g. `starter`, `growth`. |
| settings | Optional  | JSON; feature flags, defaults. |
| id, created_at, updated_at | **System** | |

---

### Party (customer / vendor / contact)

| Field      | Who fills | Notes |
|------------|-----------|--------|
| type       | **You**   | `organization` or `person`. |
| name       | **You**   | Required. |
| legal_name | Optional  | For GST/invoices. |
| email      | Optional  | |
| phone      | Optional  | |
| address    | Optional  | JSON: `{ "line1", "city", "state", "pincode" }`. |
| gstin      | Optional  | For Indian compliance. |
| pan        | Optional  | |
| tax_status | Optional  | e.g. registered, unregistered. |
| metadata   | Optional  | Custom fields. |
| tenant_id, id, created_at, updated_at, created_by | **System** | |

**Party role** (customer/vendor/employee): **You** set `party_id`, `role`; system sets `tenant_id`, `id`.

---

### Lead (CRM)

| Field              | Who fills | Notes |
|--------------------|-----------|--------|
| name               | **You**   | Required. |
| email              | Optional  | |
| phone              | Optional  | |
| company_name       | Optional  | |
| source             | **You**   | e.g. `website`, `referral`. |
| status             | **You**   | e.g. `new`, `qualified`. |
| assigned_to_id     | Optional  | Party (employee) UUID. |
| converted_party_id, converted_at | **System** (on convert) | |
| tenant_id, id, created_at, updated_at, created_by | **System** | |

---

### Deal (CRM)

| Field                  | Who fills | Notes |
|------------------------|-----------|--------|
| party_id               | Optional  | Customer (set when lead converts or later). |
| pipeline_id            | **You**   | Required. |
| pipeline_stage_id      | **You**   | Required. |
| name                   | **You**   | Required. |
| value                  | **You**   | Deal value (decimal). |
| currency               | **You**   | Default INR. |
| expected_close_date    | Optional  | |
| source_transaction_id  | Optional  | Link to Quote/Order. |
| assigned_to_id         | Optional  | |
| closed_at              | **System** (when won/lost) or **You** | |
| tenant_id, id, created_at, updated_at, created_by | **System** | |

---

### Transaction (Quote / Order / Invoice / Bill / Payment)

| Field    | Who fills | Notes |
|----------|-----------|--------|
| type     | **You**   | `quote`, `order`, `invoice`, `bill`, `payment`, `journal`, etc. |
| party_id | **You**   | Customer (invoice/order) or vendor (bill). |
| date     | **You**   | Document date. |
| due_date | Optional  | |
| currency | **You**   | Default INR. |
| source_transaction_id | **System** (when creating e.g. Invoice from Order) or **You** | |
| number   | **You** or **System** | If system: generated (e.g. INV-00001). Currently create_invoice generates it. |
| status   | **System** (workflow) or **You** | draft → submitted → approved → completed. |
| total_amount, tax_amount | **System** (from lines) or **You** | Prefer compute from lines. |
| workflow_instance_id | **System** (when workflow started) | |
| tenant_id, org_id, id, created_at, updated_at, created_by | **System** | |

**Transaction line**: **You** fill `product_id`, `description`, `quantity`, `unit`, `unit_price`, `tax_code`; **system** can set `amount` = quantity × unit_price, and `sequence`, `type` (e.g. item).

---

### Product

| Field         | Who fills | Notes |
|---------------|-----------|--------|
| sku           | **You**   | Required, unique per tenant. |
| name          | **You**   | Required. |
| type          | **You**   | `goods` or `service`. |
| unit          | **You**   | e.g. pcs, kg. |
| default_price | Optional  | |
| tax_code      | Optional  | |
| metadata      | Optional  | e.g. `{ "lead_time_days": 7 }` for reorder AI. |
| tenant_id, id, created_at, updated_at | **System** | |

---

### Pipeline / Pipeline stage (CRM setup)

| Field       | Who fills | Notes |
|-------------|-----------|--------|
| name        | **You**   | e.g. Sales. |
| is_default  | **You**   | |
| stages      | **You**   | For each stage: name, sequence, is_won, is_lost. |
| tenant_id, id, etc. | **System** | |

---

### Activity (task / call / email)

| Field          | Who fills | Notes |
|----------------|-----------|--------|
| type           | **You**   | task, call, email, meeting. |
| subject        | **You**   | Required. |
| description    | Optional  | |
| due_at         | Optional  | |
| entity_type    | **You**   | deal, party, transaction, lead. |
| entity_id      | **You**   | UUID of that entity. |
| assigned_to_id | Optional  | |
| completed_at   | **You** or **System** | When done. |
| tenant_id, id, created_at, updated_at | **System** | |

---

## 2. What You Should Do (in order)

### Step 1: Run the stack (today)

1. Start DB + RabbitMQ:  
   `docker compose up -d`
2. Backend:  
   `cd backend` → create venv, `pip install -r requirements.txt`, `uvicorn app.main:app --reload --port 8000`
3. Open:  
   http://localhost:8000/health  
   http://localhost:8000/docs

### Step 2: Create a tenant and seed (so APIs return data)

- Either run a **seed script** that inserts one row into `tenant` (slug, name, plan),  
- Or add a **one-off REST or script** that inserts a tenant (and optionally a default pipeline + stages).
- Set **.env**:  
  `DEFAULT_TENANT_SLUG=acme`  
  (use the slug you inserted) so you don’t need to send `X-Tenant-Slug` on every request.

### Step 3: Try the APIs

- **GraphQL** (http://localhost:8000/api/v1/graphql):  
  Query `tenants { id slug name plan }` — should return your tenant.
- **REST**:  
  GET `/api/v1/tenants/me` with header `X-Tenant-Slug: acme` — should return that tenant.
- Create **Party** (customer), **Product**, **Transaction** (order/invoice) via mutations or REST if you add them; then try **workflow** (start workflow on an order, fire transition) and **AI** (GET `/api/v1/ai/inventory/forecast?product_id=...`).

### Step 4: Add the first “create” APIs you need

- Right now you have mostly **read** (GraphQL queries, REST tenants/me, AI forecast).  
- Add **mutations or REST** for what you’ll actually create: e.g. **Create Tenant**, **Create Party**, **Create Product**, **Create Transaction (draft order)**, **Start workflow**, **Fire transition**.  
- In those APIs: **you fill** the manual fields above; **system fills** tenant_id (from context), id, created_at, number (if you generate it), status (e.g. draft), workflow_instance_id (when you start a workflow).

### Step 5: Align with the vision (from VISION_EVALUATION.md)

1. **Workflow-first UI** — Build one flow in Next.js (e.g. Lead → Deal → Order → Invoice) where screens and buttons come from workflow state and allowed events.
2. **Auth** — Add JWT + tenant + user; RBAC so “who can approve” and tenant scoping are enforced.
3. **AI in context** — Expose forecast/recommendations in GraphQL (e.g. on Product) and/or show “Reorder recommended” in the product/order flow.
4. **Business Graph** — Add GraphQL types that return party + deals + open invoices in one query for “customer 360” screens.
5. **One industry template** — Define one vertical (e.g. Trading) with preset workflows, chart of accounts, and optional seed data.
6. **Plugin contract** — Define how custom workflows, fields, and reports plug in without changing core.

---

## 3. Quick reference: “I want to…”

| Goal | What to do |
|------|------------|
| Run the app | `docker compose up -d`, then `uvicorn app.main:app --reload` in backend. |
| Have a tenant | Insert one row in `tenant` (slug, name, plan); set `DEFAULT_TENANT_SLUG` in .env. |
| Create a customer | Add a Create Party API; you fill name, type, email, phone, address, gstin; system fills tenant_id, id, timestamps. |
| Create an order | Add a Create Transaction API; you fill type=order, party_id, date, lines (product_id, qty, unit_price); system can set number, status=draft, total from lines. |
| Use workflow | Start workflow on the order (entity_type=transaction, entity_id=order id); then fire submit → approve → invoice; system updates status and can create invoice. |
| Use AI forecast | GET `/api/v1/ai/inventory/forecast?product_id=<uuid>&horizon_days=30` with tenant header; system uses StockMovement + invoice lines. |
| Build the product | Follow Step 5 above: workflow UI, auth, AI in context, Business Graph, one industry, plugins. |

---

**Summary:**  
- **Manual:** Business data you enter: tenant slug/name/plan, party name/type/contact/tax, lead/deal info, transaction type/party/date/lines, product sku/name/unit, pipeline/stages, activity subject/entity.  
- **System:** tenant_id, ids, timestamps, status (from workflow), number (if generated), total/tax from lines, workflow_instance_id, created_by (when auth exists).  
- **What to do:** Run stack → seed tenant → try APIs → add create/mutation APIs for the entities you need → then workflow-first UI, auth, AI in context, Business Graph, one industry template, plugin contract.
