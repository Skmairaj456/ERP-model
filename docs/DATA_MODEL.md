# PP ERP — Unified Data Model

## 1. Design Goals

- **One source of truth**: Parties, transactions, and line items are shared across Finance, CRM, Inventory, HR.
- **Workflow-friendly**: Entities have lifecycle state; workflows advance state and link entities (e.g. Order → Invoice).
- **Multi-tenant**: Every business entity has `tenant_id` (and optionally `org_id` for group companies).
- **Auditable**: Critical entities have `created_at`, `updated_at`, `created_by`, and event-sourced where needed.
- **Extensible**: Plugin-friendly via `metadata` JSONB and optional custom tables keyed by `tenant_id`.

---

## 2. Core Entities (Unified)

### 2.1 Tenant & Organization

```
tenant
  id (PK), slug, name, plan, settings (JSONB), created_at, updated_at

org (optional; for group companies)
  id (PK), tenant_id (FK), name, legal_name, gstin, address (JSONB), ...
```

### 2.2 Party (Unified Actor)

Customers, vendors, and employees are **parties** with roles.

```
party
  id (PK), tenant_id (FK), type (enum: organization | person)
  name, legal_name, email, phone, address (JSONB)
  gstin, pan, tax_status
  metadata (JSONB), created_at, updated_at, created_by

party_role
  id (PK), party_id (FK), tenant_id (FK)
  role (enum: customer | vendor | employee | contact)
  effective_from, effective_to
  metadata (JSONB)
```

### 2.3 Transaction (Unified Document)

Invoices, bills, orders, quotes, and journal entries are **transactions** with a common shape.

```
transaction
  id (PK), tenant_id (FK), org_id (FK, nullable)
  type (enum: quote | order | invoice | bill | payment | journal | adjustment | ...)
  number (business number, unique per tenant + type)
  party_id (FK, nullable)   -- customer or vendor
  date, due_date
  status (enum: draft | submitted | approved | completed | cancelled)
  workflow_instance_id (FK, nullable)  -- link to workflow engine
  currency, total_amount, tax_amount, metadata (JSONB)
  created_at, updated_at, created_by

transaction_line
  id (PK), transaction_id (FK), tenant_id (FK)
  sequence, type (enum: item | tax | discount | shipping | ...)
  product_id (FK, nullable), description, quantity, unit, unit_price, amount, tax_code
  metadata (JSONB)
```

### 2.4 Product & Inventory

```
product
  id (PK), tenant_id (FK), sku, name, type (goods | service), unit
  default_price, tax_code, metadata (JSONB), created_at, updated_at

warehouse
  id (PK), tenant_id (FK), code, name, address (JSONB), is_default

stock
  id (PK), tenant_id (FK), product_id (FK), warehouse_id (FK)
  quantity, reserved_quantity, unit
  updated_at
  UNIQUE(tenant_id, product_id, warehouse_id)

stock_movement
  id (PK), tenant_id (FK), product_id (FK), warehouse_id (FK)
  type (in | out | transfer | adjustment), quantity, reference_type, reference_id
  created_at, created_by
```

### 2.5 HR (Employees as Parties)

```
employee
  id (PK), tenant_id (FK), party_id (FK)  -- party with role=employee
  employee_number, department_id (FK), designation, joining_date, leaving_date
  reporting_to_id (FK, self), metadata (JSONB)

department
  id (PK), tenant_id (FK), name, code, parent_id (FK, nullable)

attendance
  id (PK), tenant_id (FK), employee_id (FK), date, check_in, check_out, status, metadata

payroll_run
  id (PK), tenant_id (FK), period_start, period_end, status, approved_at, approved_by
payroll_line
  id (PK), payroll_run_id (FK), employee_id (FK), gross, deductions (JSONB), net, ...
```

### 2.6 Projects / Operations

```
project
  id (PK), tenant_id (FK), name, code, party_id (FK, nullable)  -- client
  status, start_date, end_date, metadata (JSONB)

project_task
  id (PK), tenant_id (FK), project_id (FK), assignee_id (FK, employee)
  title, status, due_date, estimated_hours, actual_hours
```

### 2.7 Workflow Engine (see WORKFLOW_ENGINE.md)

```
workflow_definition
  id (PK), tenant_id (FK), key, name, version, definition (JSONB), is_active

workflow_instance
  id (PK), tenant_id (FK), workflow_definition_id (FK)
  entity_type, entity_id, current_state, context (JSONB)
  started_at, updated_at, completed_at
```

### 2.8 Audit & Compliance

```
audit_log
  id (PK), tenant_id (FK), entity_type, entity_id, action, actor_id, changes (JSONB), created_at
  (Also streamed to events for ClickHouse / long-term storage)
```

---

## 3. Relationship Summary (ASCII)

```
                    ┌──────────┐
                    │  tenant  │
                    └────┬─────┘
         ┌───────────────┼───────────────┬───────────────┐
         ▼               ▼               ▼               ▼
    ┌─────────┐    ┌──────────┐    ┌─────────────┐  ┌────────────┐
    │  party  │    │  product │    │ transaction │  │ workflow_  │
    └────┬────┘    └────┬─────┘    │             │  │ definition │
         │              │          └──────┬──────┘  └─────┬──────┘
         │              │                 │               │
         │         ┌────┴────┐      ┌─────┴─────┐   ┌─────┴─────┐
         │         │ stock   │      │ trans_    │   │ workflow_ │
         │         │ movement│      │ line      │   │ instance  │
         │         └─────────┘      └───────────┘   └───────────┘
         │
    ┌────┴────────────┐
    │ party_role      │  employee → party_id
    │ employee        │  transaction.party_id → party
    │ project         │  transaction_line.product_id → product
    └─────────────────┘
```

---

## 4. Key Conventions

- **IDs**: UUID primary keys for all core entities.
- **tenant_id**: Non-nullable on every business table; enforced in app and optionally in DB.
- **Soft delete**: Prefer `deleted_at` where needed; avoid hard deletes for compliance.
- **Numbers**: `transaction.number` is human-readable and unique per (tenant, type).
- **Currency**: Single currency per transaction; multi-currency can add `exchange_rate` and `base_currency` later.

---

## 5. GST / India Compliance (Extension)

- `party.gstin`, `party.tax_status`; `transaction` can have `gst_tax_breakup` (JSONB) or normalized GST line table.
- Invoices and bills can generate GSTR-1 / GSTR-2–ready exports (plugin or core module).

---

## 6. Next Steps

- Create SQL migrations for the core tables (tenant, party, transaction, transaction_line, product, warehouse, stock).
- Add workflow_definition and workflow_instance tables.
- Implement GraphQL types and resolvers that join across these entities (unified Business Graph).
