# PP ERP — System Architecture

## 1. High-Level Vision

A **workflow-first, AI-native ERP** where:
- Users follow **workflows** (e.g. "Lead → Quote → Order → Invoice → Payment") instead of switching apps.
- One **unified data model** (Business Graph) connects parties, transactions, inventory, and people.
- **AI** provides forecasting, anomaly detection, and recommendations, not just dashboards.
- **Customization** is plugin-based and version-proof; core stays stable.

---

## 2. System Context (ASCII)

```
                    ┌─────────────────────────────────────────────────────────┐
                    │                    PP ERP PLATFORM                       │
                    │  ┌─────────────┐  ┌─────────────┐  ┌─────────────────┐  │
                    │  │  Next.js    │  │  GraphQL    │  │  Workflow       │  │
                    │  │  Frontend   │──│  Gateway    │──│  Engine         │  │
                    │  │  (Workflows)│  │  (Unified)  │  │  (State Machine)│  │
                    │  └─────────────┘  └──────┬──────┘  └────────┬────────┘  │
                    │                           │                   │          │
                    │  ┌────────────────────────┴───────────────────┴──────┐  │
                    │  │              Domain Services Layer                  │  │
                    │  │  Finance | CRM | Inventory | HR | Projects | Audit  │  │
                    │  └────────────────────────┬──────────────────────────┘  │
                    │                            │                              │
                    │  ┌─────────────────────────┴──────────────────────────┐  │
                    │  │           Unified Data Layer (PostgreSQL)           │  │
                    │  │  Tenants | Parties | Transactions | Workflow State  │  │
                    │  └────────────────────────────────────────────────────┘  │
                    │                            │                              │
                    │  ┌─────────────────────────┼──────────────────────────┐  │
                    │  │  Events (Kafka/RabbitMQ) │  Analytics (ClickHouse)  │  │
                    │  │  Neo4j (Relationship Graph - optional)              │  │
                    │  └─────────────────────────┴──────────────────────────┘  │
                    └─────────────────────────────────────────────────────────┘
                                         │
                    ┌────────────────────┼────────────────────┐
                    │  AI Layer          │  Plugins           │
                    │  (Forecast,        │  (Industry         │
                    │   Anomaly, Recs)   │   templates)       │
                    └────────────────────┴────────────────────┘
```

---

## 3. Architectural Principles

| Principle | Meaning |
|-----------|--------|
| **Workflow-first** | Every business process is a workflow; UI and APIs are workflow-aware. No "app switching"—user is in a flow. |
| **Single source of truth** | All domains read/write the same core entities (Party, Transaction, LineItem, etc.). No duplicate masters. |
| **Tenant isolation** | Every row is tenant-scoped. DB-level isolation (schema-per-tenant or row-level `tenant_id`). |
| **Event-driven** | Domain events (OrderCreated, PaymentReceived) drive side-effects, analytics, and AI. |
| **Plugin-safe** | Custom fields, workflows, and reports live in plugins; core schema and code stay upgradeable. |

---

## 4. Technology Stack

| Layer | Choice | Rationale |
|-------|--------|-----------|
| **API** | FastAPI | Async, OpenAPI, Python ecosystem for future AI/ML. |
| **Query API** | GraphQL (Strawberry) | Unified data access, flexible queries, one endpoint. |
| **Transactional DB** | PostgreSQL | ACID, JSONB, full-text, mature. |
| **Analytics DB** | ClickHouse | OLAP, time-series, reporting. |
| **Graph (optional)** | Neo4j | Relationship graph for "Business Graph" views. |
| **Events** | RabbitMQ (then Kafka) | Decouple domains, audit, analytics pipeline. |
| **Frontend** | Next.js | SSR, workflow-based UI, role-aware. |
| **Auth** | RBAC + ABAC | Roles + attributes (e.g. department, region). |

---

## 5. Deployment & Multi-Tenancy

- **SaaS multi-tenant**: One deployment, many tenants.
- **Tenant isolation**: `tenant_id` on all business tables; optional schema-per-tenant for stricter isolation.
- **Scaling**: API and workers scale horizontally; PostgreSQL read replicas; ClickHouse for heavy reports.

---

## 6. Security

- **Auth**: JWT or session; identity provider optional (SSO).
- **RBAC**: Roles (Admin, Finance, Sales, etc.) with permissions on resources.
- **ABAC**: Policies based on attributes (e.g. "can approve if amount < X and department = Y").
- **Audit**: All mutations produce audit events; stored in audit log and optionally in ClickHouse.

---

## 7. AI Layer (Planned)

- **Inputs**: Events + snapshots from PostgreSQL/ClickHouse.
- **Use cases**: Demand forecasting, anomaly detection (e.g. unusual payments), next-best-action (e.g. follow-up on deal).
- **Delivery**: Recommendations and insights exposed via GraphQL and workflow triggers.

---

## 8. Out of Scope (V1)

- Neo4j can be added later for graph queries.
- Kafka can replace RabbitMQ when scale demands it.
- Mobile apps: start with responsive Next.js.

---

## 9. Next Steps

1. Implement unified data model (see `DATA_MODEL.md`).
2. Implement workflow engine (see `WORKFLOW_ENGINE.md`).
3. Bootstrap backend (FastAPI, tenant context, GraphQL, events).
4. Build first workflow: **Lead → Deal → Order → Invoice → Payment** (cross-domain).
5. Add first industry template (e.g. Trading / Services) and plugin hooks.
