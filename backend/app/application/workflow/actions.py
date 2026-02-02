"""
PP ERP — Workflow action execution.
Actions run on transition (e.g. update entity status, create invoice, emit event).
"""
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.domain.shared.enums import TransactionType, TransactionStatus
from app.infrastructure.db.models.transaction import Transaction, TransactionLine
from app.infrastructure.db.models.workflow import WorkflowInstance


async def execute_action(
    session: AsyncSession,
    action_def: dict,
    *,
    instance: WorkflowInstance,
    entity_type: str,
    entity_id: UUID,
    context: dict,
    event_bus: "EventBusLike | None" = None,
) -> None:
    """
    Execute a single action by type.
    action_def: from definition["actions"][action_name]
    """
    action_type = action_def.get("type", "noop")

    if action_type == "noop":
        return

    if action_type == "update_entity_status":
        status = action_def.get("status")
        if status and entity_type == "transaction":
            result = await session.execute(
                select(Transaction).where(
                    Transaction.id == entity_id,
                    Transaction.tenant_id == instance.tenant_id,
                )
            )
            txn = result.scalar_one_or_none()
            if txn and hasattr(TransactionStatus, status.upper()):
                txn.status = getattr(TransactionStatus, status.upper()).value
            elif txn:
                txn.status = status
        return

    if action_type == "create_invoice":
        if entity_type != "transaction":
            return
        # Load order
        result = await session.execute(
            select(Transaction)
            .where(
                Transaction.id == entity_id,
                Transaction.tenant_id == instance.tenant_id,
            )
            .options(selectinload(Transaction.lines))
        )
        order = result.scalar_one_or_none()
        if not order or order.type != TransactionType.ORDER.value:
            return
        # Create invoice from order: copy header + lines, set type=invoice, source_transaction_id=order.id
        invoice = Transaction(
            tenant_id=order.tenant_id,
            org_id=order.org_id,
            type=TransactionType.INVOICE.value,
            number=await _next_number(session, order.tenant_id, TransactionType.INVOICE.value),
            party_id=order.party_id,
            date=order.date,
            due_date=order.due_date,
            status=TransactionStatus.DRAFT.value,
            currency=order.currency,
            total_amount=order.total_amount,
            tax_amount=order.tax_amount,
            source_transaction_id=order.id,
            metadata_=order.metadata_,
        )
        session.add(invoice)
        await session.flush()
        for line in order.lines:
            session.add(
                TransactionLine(
                    tenant_id=line.tenant_id,
                    transaction_id=invoice.id,
                    sequence=line.sequence,
                    type=line.type,
                    product_id=line.product_id,
                    description=line.description,
                    quantity=line.quantity,
                    unit=line.unit,
                    unit_price=line.unit_price,
                    amount=line.amount,
                    tax_code=line.tax_code,
                    metadata_=line.metadata_,
                )
            )
        return

    if action_type == "complete_workflow":
        # Caller will set instance.completed_at after action run
        return

    if action_type == "emit_event" and event_bus:
        topic = action_def.get("topic", "workflow.transitioned")
        payload_extra = action_def.get("payload_extra") or {}
        payload = {
            "workflow_instance_id": str(instance.id),
            "entity_type": entity_type,
            "entity_id": str(entity_id),
            "current_state": instance.current_state,
            **payload_extra,
        }
        await event_bus.publish(topic, payload)
        return


async def _next_number(session: AsyncSession, tenant_id: UUID, txn_type: str) -> str:
    """Generate next transaction number for tenant + type. Simple seq for V1."""
    from sqlalchemy import func
    result = await session.execute(
        select(func.count(Transaction.id)).where(
            Transaction.tenant_id == tenant_id,
            Transaction.type == txn_type,
        )
    )
    count = result.scalar() or 0
    return f"INV-{count + 1:05d}"  # e.g. INV-00001


# Type for optional event bus (avoid circular import)
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.infrastructure.events.bus import EventBus
    EventBusLike = EventBus
else:
    EventBusLike = object
