"""
PP ERP — Workflow engine service.
Executes state transitions: validate guard, update state, run action, persist history, emit event.
"""
from uuid import UUID
from typing import Optional, Any
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.db.models.workflow import WorkflowDefinition, WorkflowInstance
from app.infrastructure.db.models.workflow_history import WorkflowInstanceHistory
from app.infrastructure.db.models.transaction import Transaction
from app.application.workflow.guards import evaluate_guard
from app.application.workflow.actions import execute_action

# Optional event bus (injected or default InMemoryEventBus)
try:
    from app.infrastructure.events.bus import InMemoryEventBus
    _default_event_bus: Optional[Any] = InMemoryEventBus()
except Exception:
    _default_event_bus = None


class WorkflowEngineError(Exception):
    """Raised when transition is not allowed or definition is invalid."""
    pass


async def get_workflow_definition(
    session: AsyncSession,
    tenant_id: UUID,
    key: str,
    active_only: bool = True,
) -> Optional[WorkflowDefinition]:
    q = (
        select(WorkflowDefinition)
        .where(
            WorkflowDefinition.tenant_id == tenant_id,
            WorkflowDefinition.key == key,
        )
    )
    if active_only:
        q = q.where(WorkflowDefinition.is_active == True)
    result = await session.execute(q)
    return result.scalar_one_or_none()


async def get_entity_snapshot(
    session: AsyncSession,
    entity_type: str,
    entity_id: UUID,
    tenant_id: UUID,
) -> dict[str, Any]:
    """Load entity and return a JSON-serializable snapshot for guard evaluation."""
    if entity_type == "transaction":
        result = await session.execute(
            select(Transaction).where(
                Transaction.id == entity_id,
                Transaction.tenant_id == tenant_id,
            )
        )
        txn = result.scalar_one_or_none()
        if not txn:
            return {}
        return {
            "total_amount": float(txn.total_amount) if txn.total_amount is not None else 0,
            "tax_amount": float(txn.tax_amount) if txn.tax_amount is not None else 0,
            "status": txn.status,
            "type": txn.type,
            "number": txn.number,
        }
    return {}


async def start_workflow(
    session: AsyncSession,
    tenant_id: UUID,
    workflow_definition_id: UUID,
    entity_type: str,
    entity_id: UUID,
    context: Optional[dict] = None,
) -> WorkflowInstance:
    """Create a new workflow instance in initial state."""
    result = await session.execute(
        select(WorkflowDefinition).where(
            WorkflowDefinition.id == workflow_definition_id,
            WorkflowDefinition.tenant_id == tenant_id,
        )
    )
    wf_def = result.scalar_one_or_none()
    if not wf_def:
        raise WorkflowEngineError("Workflow definition not found")
    defn = wf_def.definition
    initial = defn.get("initial_state")
    if not initial:
        raise WorkflowEngineError("Workflow definition has no initial_state")
    instance = WorkflowInstance(
        tenant_id=tenant_id,
        workflow_definition_id=workflow_definition_id,
        entity_type=entity_type,
        entity_id=entity_id,
        current_state=initial,
        context=context or {},
    )
    session.add(instance)
    await session.flush()

    # Link entity to workflow instance (e.g. Transaction.workflow_instance_id)
    if entity_type == "transaction":
        result = await session.execute(
            select(Transaction).where(
                Transaction.id == entity_id,
                Transaction.tenant_id == tenant_id,
            )
        )
        txn = result.scalar_one_or_none()
        if txn:
            txn.workflow_instance_id = instance.id
            await session.flush()

    return instance


def _get_transition(definition: dict, from_state: str, event: str) -> Optional[dict]:
    """Return transition config for (from_state, event) or None."""
    for t in definition.get("transitions", []):
        if t.get("from") == from_state and t.get("event") == event:
            return t
    return None


async def fire_transition(
    session: AsyncSession,
    instance_id: UUID,
    event: str,
    actor_id: Optional[UUID] = None,
    payload: Optional[dict] = None,
    actor_roles: Optional[list[str]] = None,
    event_bus: Optional[Any] = None,
) -> WorkflowInstance:
    """
    Fire a transition event on a workflow instance.
    Validates guard, updates current_state, runs action, persists history, emits event.
    """
    result = await session.execute(
        select(WorkflowInstance).where(WorkflowInstance.id == instance_id)
    )
    instance = result.scalar_one_or_none()
    if not instance:
        raise WorkflowEngineError("Workflow instance not found")
    result_def = await session.execute(
        select(WorkflowDefinition).where(
            WorkflowDefinition.id == instance.workflow_definition_id
        )
    )
    wf_def = result_def.scalar_one_or_none()
    if not wf_def:
        raise WorkflowEngineError("Workflow definition not found")
    defn = wf_def.definition
    if instance.completed_at:
        raise WorkflowEngineError("Workflow instance already completed")

    trans = _get_transition(defn, instance.current_state, event)
    if not trans:
        raise WorkflowEngineError(
            f"No transition for event '{event}' from state '{instance.current_state}'"
        )
    to_state = trans.get("to")
    if not to_state:
        raise WorkflowEngineError("Transition has no 'to' state")

    # Evaluate guard
    guard_name = trans.get("guard")
    if guard_name and defn.get("guards") and guard_name in defn["guards"]:
        entity_snapshot = await get_entity_snapshot(
            session, instance.entity_type, instance.entity_id, instance.tenant_id
        )
        ctx = instance.context or {}
        if payload:
            ctx = {**ctx, **payload}
        allowed = evaluate_guard(
            defn["guards"][guard_name],
            context=ctx,
            entity=entity_snapshot,
            actor_roles=actor_roles or [],
        )
        if not allowed:
            raise WorkflowEngineError(f"Guard '{guard_name}' did not pass for event '{event}'")

    from_state_prev = instance.current_state
    instance.current_state = to_state
    instance.updated_at = datetime.now(timezone.utc)
    if payload:
        instance.context = {**(instance.context or {}), **payload}

    # Persist history
    session.add(
        WorkflowInstanceHistory(
            tenant_id=instance.tenant_id,
            workflow_instance_id=instance.id,
            from_state=from_state_prev,
            to_state=to_state,
            event=event,
            actor_id=actor_id,
        )
    )
    await session.flush()

    # Run action
    action_name = trans.get("action")
    if action_name and defn.get("actions") and action_name in defn["actions"]:
        bus = event_bus or _default_event_bus
        await execute_action(
            session,
            defn["actions"][action_name],
            instance=instance,
            entity_type=instance.entity_type,
            entity_id=instance.entity_id,
            context=instance.context or {},
            event_bus=bus,
        )
        if action_name and defn["actions"][action_name].get("type") == "complete_workflow":
            instance.completed_at = datetime.now(timezone.utc)
            await session.flush()

    # Emit domain event (unless action already did)
    bus = event_bus or _default_event_bus
    if bus:
        await bus.publish(
            "workflow.transitioned",
            {
                "workflow_instance_id": str(instance.id),
                "entity_type": instance.entity_type,
                "entity_id": str(instance.entity_id),
                "from_state": from_state_prev,
                "to_state": to_state,
                "event": event,
                "actor_id": str(actor_id) if actor_id else None,
            },
        )

    return instance


async def get_allowed_events(
    session: AsyncSession,
    instance_id: UUID,
    actor_roles: Optional[list[str]] = None,
    entity_snapshot: Optional[dict] = None,
) -> list[str]:
    """
    Return list of event names allowed from current state.
    If actor_roles and entity_snapshot are provided, filter by guard evaluation.
    """
    result = await session.execute(
        select(WorkflowInstance).where(WorkflowInstance.id == instance_id)
    )
    instance = result.scalar_one_or_none()
    if not instance:
        return []
    result_def = await session.execute(
        select(WorkflowDefinition).where(
            WorkflowDefinition.id == instance.workflow_definition_id
        )
    )
    wf_def = result_def.scalar_one_or_none()
    if not wf_def:
        return []
    defn = wf_def.definition
    current = instance.current_state
    ctx = instance.context or {}
    snapshot = entity_snapshot
    if snapshot is None and instance.entity_type and instance.entity_id:
        snapshot = await get_entity_snapshot(
            session, instance.entity_type, instance.entity_id, instance.tenant_id
        )
    snapshot = snapshot or {}
    roles = actor_roles or []
    allowed = []
    for t in defn.get("transitions", []):
        if t.get("from") != current:
            continue
        guard_name = t.get("guard")
        if guard_name and defn.get("guards") and guard_name in defn["guards"]:
            if not evaluate_guard(
                defn["guards"][guard_name],
                context=ctx,
                entity=snapshot,
                actor_roles=roles,
            ):
                continue
        allowed.append(t["event"])
    return list(dict.fromkeys(allowed))
