# PP ERP — Unified Data Model: Finance + CRM

Single source of truth for **CRM** (Leads → Deals → Quotes/Orders) and **Finance** (Invoices, Bills, Payments, GST, Journal). All customer-facing documents and money flow share **Party** and **Transaction**; CRM adds Lead/Deal/Activity; Finance adds allocation, chart of accounts, and GST.

---

## 1. Design principles

| Principle | Application |
|-----------|-------------|
| **One Party, one truth** | Customer = Party with role `customer`. Lead converts to Party; Deal and all documents reference `party_id`. |
| **One Transaction shape** | Quote, Order, Invoice, Bill, Payment, Journal, Credit/Debit Note are the same table with `type` + optional links (`source_transaction_id`, `order_id` on invoice). |
| **CRM ↔ Finance flow** | Deal can link to Quote/Order; Order links to Invoice(s); Invoice links to Payment via allocation. |
| **Multi-tenant** | Every table has `tenant_id`. |
| **GST-ready** | Party has `gstin`; transactions have tax breakdown (document or line level); export-friendly for GSTR-1/2. |

---

## 2. Entity overview (Finance + CRM)

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  CRM                                                                         │
│  lead → (convert) → party + deal → quote → order → invoice → payment         │
│         pipeline_stage   activity (task, call, email)                         │
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│  FINANCE                                                                     │
│  transaction (quote | order | invoice | bill | payment | journal | cn/dn)    │
│  transaction_line   payment_allocation   account   journal_line              │
│  (GST: party.gstin, transaction tax_amount, gst_breakup JSONB or lines)     │
└─────────────────────────────────────────────────────────────────────────────┘

Shared: tenant, party, party_role, transaction, transaction_line
```

---

## 3. Core shared entities (recap)

### 3.1 Party (unified customer / vendor / contact)

```
party
  id (PK), tenant_id (FK)
  type (organization | person), name, legal_name, email, phone, address (JSONB)
  gstin, pan, tax_status
  metadata (JSONB), created_at, updated_at, created_by

party_role
  id (PK), party_id (FK), tenant_id (FK)
  role (customer | vendor | employee | contact)
  effective_from, effective_to, metadata (JSONB)
```

- **CRM**: Lead converts to Party (customer) and optionally a Contact (person under same org).
- **Finance**: Invoices/Bills reference `party_id`; Payments can be from/to party; Journal lines reference account, not party (party optional on journal for narrative).

### 3.2 Transaction (unified document)

```
transaction
  id (PK), tenant_id (FK), org_id (FK, nullable)
  type (quote | order | invoice | bill | payment | journal | adjustment | credit_note | debit_note)
  number (unique per tenant + type)
  party_id (FK, nullable)   -- customer for quote/order/invoice; vendor for bill
  date, due_date
  status (draft | submitted | approved | completed | cancelled)
  workflow_instance_id (FK, nullable)
  currency, total_amount, tax_amount
  source_transaction_id (FK → transaction, nullable)  -- e.g. invoice from order
  metadata (JSONB), created_at, updated_at, created_by

transaction_line
  id (PK), transaction_id (FK), tenant_id (FK)
  sequence, type (item | tax | discount | shipping | other)
  product_id (FK, nullable), description, quantity, unit, unit_price, amount
  tax_code, metadata (JSONB)
```

- **CRM**: Quote and Order are `transaction` with `type = quote | order`; Deal can link to latest Quote/Order.
- **Finance**: Invoice, Bill, Payment, Journal, Credit/Debit Note same table; links: Invoice.`source_transaction_id` = Order.id; Payment allocated via `payment_allocation`.

---

## 4. CRM entities

### 4.1 Lead (pre-customer)

```
lead
  id (PK), tenant_id (FK)
  name, email, phone, company_name
  source (website | referral | campaign | other), status (new | contacted | qualified | converted | lost)
  assigned_to_id (FK → party/employee, nullable)
  converted_party_id (FK → party, nullable)   -- set when converted
  converted_at (nullable)
  metadata (JSONB), created_at, updated_at, created_by
```

- **Convert**: Create Party (customer), optionally Deal; set `converted_party_id` and `converted_at`.

### 4.2 Pipeline and stage

```
pipeline
  id (PK), tenant_id (FK), name, is_default (bool)

pipeline_stage
  id (PK), tenant_id (FK), pipeline_id (FK)
  name, sequence, is_won (bool), is_lost (bool)
```

- Deal belongs to a pipeline and a stage; `is_won` / `is_lost` drive reporting (Won = closed won, Lost = closed lost).

### 4.3 Deal (opportunity)

```
deal
  id (PK), tenant_id (FK)
  party_id (FK → party, nullable)   -- customer; may be set after lead convert or created separately
  pipeline_id (FK), pipeline_stage_id (FK)
  name, value (decimal), currency
  expected_close_date, closed_at (nullable)
  source_transaction_id (FK → transaction, nullable)   -- e.g. latest quote/order linked to deal
  assigned_to_id (FK → party/employee, nullable)
  metadata (JSONB), created_at, updated_at, created_by
```

- **Flow**: Deal → Quote (transaction type quote) → Order (transaction type order) → Invoice (transaction type invoice). Deal.`source_transaction_id` can point to Quote or Order.

### 4.4 Activity (tasks, calls, emails)

```
activity
  id (PK), tenant_id (FK)
  type (task | call | email | meeting | other)
  subject, description (text), due_at, completed_at (nullable)
  entity_type (string)   -- "deal" | "party" | "transaction" | "lead"
  entity_id (UUID)
  assigned_to_id (FK, nullable), created_by_id (FK, nullable)
  metadata (JSONB), created_at, updated_at
```

- Polymorphic link: `(entity_type, entity_id)` to Deal, Party, Transaction, or Lead.

---

## 5. Finance entities

### 5.1 Transaction links (document chain)

- **Invoice from Order**: `transaction.source_transaction_id = order.id` (invoice.type = invoice, order.type = order).
- **Credit note against Invoice**: `transaction.source_transaction_id = original_invoice.id`, type = credit_note.
- **Payment**: type = payment; allocation to invoices/bills via `payment_allocation`.

### 5.2 Payment allocation

```
payment_allocation
  id (PK), tenant_id (FK)
  payment_id (FK → transaction, type=payment)
  transaction_id (FK → transaction)   -- invoice or bill being paid
  amount_allocated (decimal), currency
  created_at
  UNIQUE(payment_id, transaction_id) or allow multiple partial allocations per (payment, invoice)
```

- One Payment (transaction) can allocate to many Invoices/Bills; one Invoice can receive many PaymentAllocations (partial payments).
- Sum of `amount_allocated` for a `transaction_id` should not exceed transaction.total_amount (enforce in app).

### 5.3 Chart of accounts and journal

```
account
  id (PK), tenant_id (FK)
  code (e.g. 1000, 2000), name
  type (asset | liability | equity | income | expense)
  parent_id (FK → account, nullable)
  is_system (bool), metadata (JSONB), created_at, updated_at
```

```
journal_line
  id (PK), tenant_id (FK)
  transaction_id (FK → transaction, type=journal)
  account_id (FK → account)
  debit (decimal), credit (decimal)
  narrative (text, nullable), reference_type, reference_id (e.g. link to invoice)
  sequence
  CONSTRAINT: debit >= 0, credit >= 0; per journal sum(debit) = sum(credit)
```

- **Journal** = one transaction with type=journal; lines in `journal_line` (double-entry). Party optional on transaction for narrative (e.g. “Payment from X”).

### 5.4 GST (India)

- **Party**: `gstin`, `tax_status` (registered / unregistered / consumer).
- **Transaction**: `total_amount`, `tax_amount`; optional `gst_breakup` (JSONB) at document level, e.g. `{ "cgst": 900, "sgst": 900, "igst": 0 }` or line-level tax in `transaction_line` with tax_code (e.g. GST@18%).
- **Export**: GSTR-1/2 from transaction + party (plugin or reporting module).

---

## 6. Relationship diagram (Finance + CRM)

```
                         ┌──────────┐
                         │  tenant  │
                         └────┬─────┘
    ┌─────────────────────────┼─────────────────────────┐
    ▼                         ▼                         ▼
┌─────────┐            ┌───────────┐            ┌─────────────┐
│  lead   │──convert───▶│  party    │◀───────────│  deal       │
└─────────┘            └─────┬─────┘            └──────┬──────┘
                             │                        │
                             │ party_id    source_transaction_id
                             ▼                        ▼
                      ┌─────────────┐          ┌─────────────┐
                      │ transaction │◀─────────│  (quote /   │
                      │ (quote,     │  source  │   order)    │
                      │  order,     │  _trans  └─────────────┘
                      │  invoice,   │
                      │  bill,      │
                      │  payment,   │
                      │  journal)   │
                      └──────┬──────┘
                             │
         ┌───────────────────┼───────────────────┐
         ▼                   ▼                   ▼
  ┌──────────────┐   ┌─────────────────┐   ┌──────────────┐
  │ trans_line   │   │ payment_         │   │ journal_line │
  │              │   │ allocation      │   │ → account    │
  └──────────────┘   └─────────────────┘   └──────────────┘

  pipeline → pipeline_stage → deal
  activity (entity_type, entity_id) → deal | party | transaction | lead
  account (parent_id self-ref) → journal_line
```

---

## 7. Key flows

### 7.1 Lead → Customer → Deal → Order → Invoice → Payment

1. **Lead** created (name, email, company).
2. **Convert**: Create **Party** (customer), create **Deal** with `party_id`; set lead.`converted_party_id`, `converted_at`.
3. **Quote**: Create **Transaction** (type=quote, party_id=customer); optionally set deal.`source_transaction_id` = quote.id.
4. **Order**: Create **Transaction** (type=order, party_id=customer, source_transaction_id=quote.id); set deal.`source_transaction_id` = order.id.
5. **Invoice**: Create **Transaction** (type=invoice, party_id=customer, source_transaction_id=order.id).
6. **Payment**: Create **Transaction** (type=payment, party_id=customer); create **PaymentAllocation**(payment_id, transaction_id=invoice.id, amount_allocated).

### 7.2 Vendor Bill → Payment

1. **Bill**: Transaction (type=bill, party_id=vendor).
2. **Payment**: Transaction (type=payment, party_id=vendor); PaymentAllocation(payment_id, transaction_id=bill.id, amount_allocated).

### 7.3 Journal entry (e.g. manual adjustment)

1. **Transaction** (type=journal, party_id optional).
2. **JournalLine** rows: account_id, debit/credit; sum(debit) = sum(credit).

---

## 8. Conventions

- **IDs**: UUID for all PKs.
- **Numbers**: `transaction.number` human-readable, unique per (tenant, type).
- **Currency**: One currency per transaction; multi-currency later with exchange_rate.
- **Soft delete**: Prefer `deleted_at` where needed for compliance.
- **Tenant**: All tables have `tenant_id`; enforce in API and DB.

---

## 9. Implementation checklist

- [ ] Add `source_transaction_id` to `transaction` (self-FK).
- [ ] Add `lead`, `pipeline`, `pipeline_stage`, `deal`, `activity` tables.
- [ ] Add `payment_allocation` table.
- [ ] Add `account` and `journal_line` tables.
- [ ] Optional: `transaction.gst_breakup` (JSONB) for India.
- [ ] Workflow: Order approved → create Invoice (source_transaction_id = order.id).
- [ ] GraphQL: expose Lead, Deal, Pipeline, Activity, PaymentAllocation, Account, JournalLine; unified Party/Transaction already present.
