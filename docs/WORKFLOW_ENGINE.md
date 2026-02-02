# PP ERP — Workflow Engine Design

## 1. Role of the Workflow Engine

- **Replaces "app switching"**: User is in a workflow (e.g. "Sales: Lead → Quote → Order") rather than in "CRM" then "Finance".
- **State machine per entity**: Each order, invoice, or deal has a lifecycle; transitions are defined and validated.
- **Cross-entity flows**: One workflow can span entities (e.g. "On Order approved → create Invoice").
- **UI driver**: Screens and actions are derived from current workflow state and allowed transitions.

---

## 2. Core Concepts

| Concept | Description |
|---------|-------------|
| **Workflow definition** | Named, versioned state machine: states, transitions, guards, and actions. |
| **Workflow instance** | One run tied to an entity (e.g. `entity_type=order`, `entity_id=uuid`). Holds current state and context. |
| **State** | A node in the graph (e.g. `draft`, `submitted`, `approved`, `invoiced`). |
| **Transition** | Directed edge: `from_state → to_state`, with optional guard and side-effects. |
| **Guard** | Condition that must hold for the transition to be allowed (e.g. role, amount, custom rule). |
| **Action** | Side-effect on transition (e.g. emit event, create child entity, call webhook). |

---

## 3. Model (Stored in DB)

### workflow_definition

- `id`, `tenant_id`, `key` (e.g. `sales_order`), `name`, `version`
- `definition` (JSONB) — see schema below
- `is_active` (one active version per tenant + key)

### workflow_instance

- `id`, `tenant_id`, `workflow_definition_id`, `entity_type`, `entity_id`
- `current_state`, `context` (JSONB for variables)
- `started_at`, `updated_at`, `completed_at`

### workflow_definition JSONB schema (minimal)

```json
{
  "states": ["draft", "submitted", "approved", "invoiced", "cancelled"],
  "initial_state": "draft",
  "transitions": [
    { "from": "draft", "to": "submitted", "event": "submit", "guard": "can_submit" },
    { "from": "submitted", "to": "approved", "event": "approve", "guard": "can_approve" },
    { "from": "approved", "to": "invoiced", "event": "invoice", "action": "create_invoice" }
  ],
  "guards": {
    "can_submit": { "type": "expression", "expr": "total_amount > 0" },
    "can_approve": { "type": "role", "roles": ["finance", "admin"] }
  },
  "actions": {
    "create_invoice": { "type": "create_entity", "entity": "invoice", "mapping": "order_to_invoice" }
  }
}
```

---

## 4. Runtime Behavior

1. **Start workflow**: Create `workflow_instance` for (entity_type, entity_id), set `current_state = initial_state`.
2. **Get allowed transitions**: From definition, filter transitions where `from = current_state` and guard passes.
3. **Fire transition**: Validate event and guard; update `current_state`; run action; emit domain event; optionally persist history.
4. **UI**: Screen shows current state and buttons for each allowed transition (e.g. "Submit", "Approve").

---

## 5. Integration with Domain Layer

- **Transaction status**: Keep `transaction.status` in sync with workflow `current_state` (or derive status from workflow).
- **Events**: On every transition, emit `WorkflowTransitioned(instance_id, from, to, entity_type, entity_id)` for audit, analytics, and downstream (e.g. "Order approved" → create invoice job).

---

## 6. Guards (Examples)

- **Role**: User has role X.
- **ABAC**: Policy engine (e.g. amount < limit and department = Y).
- **Expression**: Simple expr over entity + context (e.g. `total_amount > 0`).
- **Plugin**: Call plugin to decide (e.g. custom approval matrix).

---

## 7. Actions (Examples)

- **No-op**: Just state change.
- **Emit event**: Publish to message bus.
- **Create entity**: e.g. create invoice from order (mapping in definition or in code).
- **Webhook**: Notify external system.
- **Update field**: Set entity field (e.g. `approved_at`).

---

## 8. First Workflow to Implement

**Sales Order lifecycle**

- States: `draft` → `submitted` → `approved` → `invoiced` → (optional) `closed`
- Transitions: submit, approve, reject, invoice, cancel
- On `approved` → `invoiced`: action creates Invoice transaction and links to Order.

This demonstrates workflow-first behavior and cross-entity flow without building separate "apps".

---

## 9. Implementation Notes

- Store definition in PostgreSQL; no need for a separate workflow DB in V1.
- Execution is synchronous (transition in request); async actions (e.g. create invoice) run in same request.
- History: `workflow_instance_history` table (from_state, to_state, event, actor_id, created_at) for audit trail.

---

## 10. Implemented Schema and Execution

### Definition JSON schema (validated by Pydantic)

- **states**: list of state names
- **initial_state**: one of states
- **transitions**: list of `{ from, to, event, guard?, action? }`
- **guards**: map guard name → `{ type, ... }`
  - `always`: no config
  - `role`: `{ "roles": ["finance", "admin"] }`
  - `min_amount`: `{ "field": "total_amount", "min": 0 }`
  - `expression`: `{ "expr": "entity.total_amount >= 0" }` (safe comparison only)
- **actions**: map action name → `{ type, ... }`
  - `noop`: no config
  - `update_entity_status`: `{ "status": "approved" }`
  - `create_invoice`: (no config; creates invoice from order)
  - `complete_workflow`: (sets instance.completed_at)
  - `emit_event`: `{ "topic": "...", "payload_extra": {} }`

### Execution flow (fire_transition)

1. Load instance and definition; ensure not completed.
2. Find transition for (current_state, event).
3. Evaluate guard (if any) using context, entity snapshot, actor_roles.
4. Update instance.current_state; merge payload into context.
5. Append row to workflow_instance_history.
6. Run action (if any): update_entity_status, create_invoice, etc.
7. Publish `workflow.transitioned` to event bus.

### Entity snapshot (for guards)

- For `entity_type=transaction`: load Transaction and return `{ total_amount, tax_amount, status, type, number }`.
- Other entity types: return `{}` (guards that need entity data will fail closed).

### Built-in workflow

- **sales_order**: draft → submitted → approved → invoiced | cancelled; guards `can_submit` (min_amount), `can_approve` (role); action `create_invoice` on approve→invoiced. Seed via `ensure_sales_order_workflow(session, tenant_id)`.
