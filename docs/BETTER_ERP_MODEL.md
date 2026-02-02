# PP ERP — A Better Version of the Zoho ERP Model

This document maps **Zoho ERP’s module structure** to PP ERP’s **unified, workflow-first model** and explains how PP ERP improves on Zoho’s approach.

---

## 1. Zoho ERP: What It Does

Zoho ERP is organized into **many modules**, each with its own screens, lists, and flows:

| Zoho area | Main concepts | Typical pain |
|-----------|----------------|--------------|
| **People** | Employees, Contractors, Salespersons, Workers | Separate “apps”; roles scattered. |
| **Items** | Items, Plans, Addons, Coupons, BOM | Item vs product vs service duplicated across Sales/Purchase/Inventory. |
| **Inventory** | Packages, Shipments, Assemblies, Transfer/Move orders, Picklists, Putaways, Adjustments, Stock counts | Heavy module switching; stock vs transactions not one graph. |
| **Manufacturing** | Manufacturing orders, Job cards, Shopfloor | Isolated from Sales/Inventory/Finance. |
| **Quality** | Quality templates, Rules, Inspection, Worklist | Another silo. |
| **Sales channels** | Registers, Sessions, Cash management, Retail sales | POS as separate app. |
| **Contributions** | Funds, Donors, Donations | Niche; often separate product. |
| **Beat management** | Sales regions, Routes, Journey plans | Field sales silo. |
| **Sales** | Customers, Quotes, Subscriptions, Sales orders, Invoices, Retainer invoices, Delivery challans, Credit notes, e-Way Bills, Payment links, Payment received, Sales receipts, Sales returns | Many document types; flow is “go to CRM then Finance then Inventory”. |
| **Purchases** | Vendors, Expenses, Recurring expenses, Purchase request, RFQ, Purchase orders, Receives, Returns, Bills, Recurring bills, Payments made, Batch payments, Vendor credits | Mirror of Sales; again app switching. |
| **Travel & expense** | Trips, Advances, Expense reports, Corporate cards, Budgets, Batch payments | Separate T&E app. |
| **Payroll** | Setup, Pay run, Reimbursements, Proof of investments, Salary revision, Loans, Giving, Documents | HR/Payroll silo. |
| **Time tracking** | Projects, Timesheets, Timesheet approvals | Yet another module. |
| **Accounting** | Chart of accounts, Manual journals, Journal templates, Recurring journals, Currency adjustments, Banking, Budgets, Transaction locking | Core books; linked to Sales/Purchase but via separate “books” UX. |
| **Taxes & filing** | GST filing, Form 24Q, Form 16, TDS liabilities, TDS challans | Compliance bolt-on. |
| **Reports** | Filter, group, customize reports | Report builder per module. |
| **Documents** | Upload, attach to transactions, folders | Central doc store; good. |

**Zoho limitations (API & product):**

- **API**: 10k records per query; 2 relations per select; 25 criteria; 50 columns; bulk export 200k max, 10 downloads/min; bulk write 25k records, 25MB, 500 credits/job.
- **UX**: User jumps between “CRM”, “Books”, “Inventory”, “People” — no single **flow** (e.g. “This deal → this order → this invoice”).
- **Data**: Customers in CRM vs Invoicing; Items in Inventory vs Sales — **multiple masters** for the same concept.
- **Customization**: Custom modules exist but stay **siloed**; no single Business Graph.

---

## 2. PP ERP: Better Model — Principles

| Principle | Meaning |
|-----------|--------|
| **Workflow-first** | One flow (e.g. Lead → Quote → Order → Invoice → Payment). UI and API are **flow-centric**, not “open CRM, then open Finance”. |
| **Single source of truth** | **One Party** (customer/vendor/employee/contact). **One Transaction** shape (quote, order, invoice, bill, payment, journal, adjustment, credit/debit note). **One Product** (item/service). No duplicate masters. |
| **Unified Business Graph** | One **GraphQL API** over tenants, parties, transactions, products, workflows, inventory. No 10k/2-relation/50-column limits by design; pagination and query shape are under your control. |
| **Document chaining** | Order → Invoice via `source_transaction_id`; Payment → Invoices via **allocation**. Same table, same graph. |
| **State machine per entity** | Each order, invoice, deal has a **workflow instance** (states, transitions, guards, actions). “Approve order” can auto-create invoice. |
| **AI-native** | Forecasting, reorder suggestions, anomaly detection are **first-class** (see AI_INVENTORY_FORECASTING.md); not a separate “analytics” product. |
| **Plugin-safe** | Custom fields, workflows, reports in **plugins**; core schema and code stay upgradeable. |
| **Multi-tenant from day one** | Every row has `tenant_id`; no “add multi-tenant later”. |

---

## 3. Zoho → PP ERP Mapping (Better Model)

How each Zoho area maps into PP ERP’s **unified** model:

| Zoho area | PP ERP mapping | How it’s “better” |
|-----------|----------------|-------------------|
| **People** | **Party** + **party_role** (customer, vendor, employee, contact). **Employee** extends Party. | One actor model; same party can be customer and vendor; no duplicate “contacts” in CRM vs Books. |
| **Items** | **Product** (goods/service). Plans, addons, BOM = **metadata** or **product_relation** (future). Coupons = workflow or **metadata** on transaction. | Single product master; used in Sales, Purchase, Inventory, Manufacturing. |
| **Inventory** | **Warehouse**, **stock**, **stock_movement**. Transfer/move = movement type; pick/putaway = workflow or movement. | Same product and party; stock and transactions in one graph. |
| **Manufacturing** | **Transaction** (type=manufacturing_order) + **workflow_instance**; BOM and job cards as **metadata** or child entities. | Manufacturing orders are first-class transactions; link to Sales orders and Inventory. |
| **Quality** | Workflow **guards** (e.g. “inspection passed”) + **activity** or custom entity. | Quality gates inside the same workflow engine, not a separate app. |
| **Sales channels / POS** | **Transaction** (type=sales_receipt) + **workflow** (register/session); optional **metadata** for channel. | Same transaction and party; “retail” is a flow, not a different product. |
| **Contributions** | **Party** (donor) + **Transaction** (type=donation) + **account**/allocation. | Same Party and Transaction model; funds = account or tag. |
| **Beat management** | **Party** (salesperson) + **activity** (visit) + **metadata** (region, route). Optional **territory** entity. | Beats and visits as activities and metadata; no separate “Beat app”. |
| **Sales** | **Party** (customer) + **Transaction** (quote, order, invoice, payment, credit_note) + **transaction_line** + **payment_allocation**. **Lead**, **Deal**, **Pipeline**, **Activity** for CRM. | One flow: Lead → Deal → Quote → Order → Invoice → Payment. Document chaining; no “CRM then Books”. |
| **Purchases** | **Party** (vendor) + **Transaction** (purchase_order, bill, payment, debit_note) + **transaction_line** + **payment_allocation**. | Mirror of Sales in the **same** Transaction table; same API and UI patterns. |
| **Travel & expense** | **Transaction** (type=expense) + **Party** (employee) + **workflow** (approval). Trips/advances = **metadata** or child. | Expenses are transactions; approvals are workflows. |
| **Payroll** | **Employee** (party) + **transaction** (payroll_run as header) + **journal_line** or payroll_line; **workflow** for approval. | Payroll is a first-class transaction type; links to same Party and Accounting. |
| **Time tracking** | **Project** + **activity** (timesheet) or **transaction_line** (time entry). | Time entries can feed the same Transaction/Project model. |
| **Accounting** | **Account**, **journal_line**, **transaction** (type=journal). Chart of accounts = **account** hierarchy. | Same graph; journals and invoices share Party and Product. |
| **Taxes & filing** | **Party** (gstin, tax_status); **transaction** (tax_amount, gst_breakup JSONB); export/plugins for GSTR, TDS. | Tax is part of the unified transaction; filing = report/export on top. |
| **Reports** | **GraphQL** + optional **ClickHouse** for analytics. Custom views = query + saved filters. | One API; no per-module report builder limits. |
| **Documents** | **metadata** (URLs) or **document** table (tenant_id, entity_type, entity_id, file_key). | Attachments keyed by same entity graph. |

---

## 4. PP ERP “Modules” (Product View)

PP ERP is **not** “many apps”. It is **one platform** with these **product areas** (each backed by the same data model):

| Product area | What the user sees | Backed by |
|--------------|--------------------|-----------|
| **Home / Dashboard** | KPIs, health, quick actions, demo banner | Health, DB status, tenant |
| **Organization** | Tenants (multi-tenant admin) | tenant |
| **Parties** | Customers, vendors, contacts, employees (one list with role filter) | party, party_role |
| **Sales** | Leads, Deals, Quotes, Orders, Invoices, Payments (one flow) | lead, deal, pipeline, activity, transaction (quote, order, invoice, payment), payment_allocation |
| **Purchases** | Vendors, Purchase orders, Bills, Payments | party, transaction (purchase_order, bill, payment) |
| **Inventory** | Products, Warehouses, Stock, Movements | product, warehouse, stock, stock_movement |
| **Workflows** | Definitions and instances (e.g. order approval) | workflow_definition, workflow_instance |
| **Finance** | Chart of accounts, Journals, Reports | account, journal_line, transaction |
| **AI & Insights** | Demand forecast, Reorder suggestions, Anomalies | AI inventory service + GraphQL |
| **Settings** | Organization, API, Preferences, Users (future) | tenant, config |

**Navigation** (Zoho-style sidebar) is by **product area**, not by “separate app”. Under the hood, every area uses the **same** Party, Transaction, Product, and Workflow model.

---

## 5. Summary: Why PP ERP Is a “Better Zoho” Model

| Aspect | Zoho ERP | PP ERP (better model) |
|--------|----------|------------------------|
| **Structure** | Many modules, many apps | One platform, one graph |
| **Customer/vendor** | CRM customer vs Books contact | Single **Party** with roles |
| **Documents** | Quote, Order, Invoice in different places | Single **Transaction** with type + chaining |
| **Flow** | Switch between CRM, Books, Inventory | **Workflow-first**: one flow (Lead → Order → Invoice) |
| **API** | 10k/query, 2 relations, 50 columns, bulk limits | **GraphQL**: flexible shape, pagination, no arbitrary record limits |
| **Customization** | Custom modules per module | **Plugins** + **metadata**; core stays upgradeable |
| **AI** | Separate analytics / BI | **AI-native**: forecast, reorder, anomaly in core |
| **Multi-tenant** | Yes | **Tenant_id** on every entity from day one |

---

## 6. Implementation Status (PP ERP Today)

- **Done**: Tenant, Party, Product, Transaction, Transaction_line, Workflow (definition + instance), Lead, Deal, Pipeline, Activity, Account, Journal_line, Payment_allocation, Warehouse, Stock_movement (see supabase_schema.sql). GraphQL + REST. Demo mode when DB down. Frontend: Dashboard, Tenants, Settings, top bar, sidebar.
- **Next**: Parties list (GraphQL + UI). Sales flow UI (Lead → Deal → Order → Invoice). Purchases list. Inventory (products, stock). Workflow UI (state + transitions). Auth + RBAC. AI exposed in GraphQL. Plugins contract.

This document is the **product blueprint** for building a better version of the Zoho ERP model on top of PP ERP’s unified, workflow-first architecture.
