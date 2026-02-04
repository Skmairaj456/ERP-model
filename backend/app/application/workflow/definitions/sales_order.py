"""
PP ERP — Sales Order workflow definition (SALES ORDER → INVOICE).
States: draft → submitted → approved → invoiced → paid | cancelled
Transitions: submit, approve, generate_invoice, record_payment, cancel (reason in input).
Rules: cannot invoice unless approved; cannot pay unless invoiced; cancel records reason in context.
"""
from uuid import UUID

from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.db.models.workflow import WorkflowDefinition
from app.application.workflow.schema import validate_definition

SALES_ORDER_DEFINITION = {
    "states": ["draft", "submitted", "approved", "invoiced", "paid", "cancelled"],
    "initial_state": "draft",
    "transitions": [
        {"from": "draft", "to": "submitted", "event": "submit", "guard": "can_submit"},
        {"from": "draft", "to": "cancelled", "event": "cancel", "guard": None},
        {
            "from": "submitted",
            "to": "approved",
            "event": "approve",
            "guard": "can_approve",
            "action": "set_approved",
        },
        {"from": "submitted", "to": "draft", "event": "reject", "guard": "can_approve"},
        {"from": "submitted", "to": "cancelled", "event": "cancel", "guard": None},
        {
            "from": "approved",
            "to": "invoiced",
            "event": "generate_invoice",
            "action": "create_invoice",
        },
        {"from": "approved", "to": "cancelled", "event": "cancel", "guard": None},
        {"from": "invoiced", "to": "paid", "event": "record_payment", "guard": None},
        {"from": "invoiced", "to": "cancelled", "event": "cancel", "guard": None},
        {"from": "paid", "to": "cancelled", "event": "cancel", "guard": None},
    ],
    "guards": {
        "can_submit": {"type": "min_amount", "field": "total_amount", "min": 0},
        "can_approve": {"type": "role", "roles": ["finance", "admin"]},
    },
    "actions": {
        "set_approved": {"type": "update_entity_status", "status": "approved"},
        "create_invoice": {"type": "create_invoice"},
    },
}


def get_sales_order_definition() -> dict:
    """Return validated definition dict for storage."""
    validate_definition(SALES_ORDER_DEFINITION)
    return SALES_ORDER_DEFINITION


async def ensure_sales_order_workflow(
    session: AsyncSession,
    tenant_id: UUID,
) -> WorkflowDefinition:
    """
    Ensure sales_order workflow definition exists for tenant.
    If not, create it (active). Returns the definition row.
    """
    from app.application.workflow.service import get_workflow_definition
    # Prefer active definition
    existing_active = await get_workflow_definition(
        session, tenant_id, "sales_order", active_only=True
    )
    if existing_active:
        return existing_active
    # Get latest version (any) for version increment
    result = await session.execute(
        select(WorkflowDefinition)
        .where(
            WorkflowDefinition.tenant_id == tenant_id,
            WorkflowDefinition.key == "sales_order",
        )
        .order_by(WorkflowDefinition.version.desc())
        .limit(1)
    )
    latest = result.scalar_one_or_none()
    next_version = (latest.version + 1) if latest else 1
    if latest and latest.is_active:
        latest.is_active = False
        await session.flush()
    definition = get_sales_order_definition()
    wf = WorkflowDefinition(
        tenant_id=tenant_id,
        key="sales_order",
        name="Sales Order",
        version=next_version,
        definition=definition,
        is_active=True,
    )
    session.add(wf)
    await session.flush()
    return wf
