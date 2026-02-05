"""
PP ERP — GraphQL workflow mutations.
Exposes startWorkflow and fireTransition; tenant-aware; uses application workflow service.
RBAC: workflow.start and workflow.fire enforced via context current_user.
"""
from uuid import UUID
from typing import Optional

import strawberry
from strawberry.types import Info

from app.api.v1.graphql.types import WorkflowInstanceType
from app.application.auth.guards import require_permission
from app.domain.auth.permissions import Permission
from app.infrastructure.db.session import get_async_session_factory, get_tenant_id
from app.infrastructure.db.models.workflow import WorkflowInstance
from app.application.workflow.service import (
    get_workflow_definition,
    start_workflow,
    fire_transition,
    WorkflowEngineError,
)
from app.application.workflow.definitions.sales_order import ensure_sales_order_workflow


def _workflow_instance_to_type(row: WorkflowInstance) -> WorkflowInstanceType:
    return WorkflowInstanceType(
        id=row.id,
        tenant_id=row.tenant_id,
        workflow_definition_id=row.workflow_definition_id,
        entity_type=row.entity_type,
        entity_id=row.entity_id,
        current_state=row.current_state,
        context=row.context,
        started_at=row.started_at,
        updated_at=row.updated_at,
        completed_at=row.completed_at,
    )


@strawberry.input
class StartWorkflowInput:
    """Input for starting a workflow on an entity."""
    workflow_name: str
    entity_type: str
    entity_id: UUID
    input: Optional[strawberry.scalars.JSON] = None


@strawberry.input
class FireTransitionInput:
    """Input for firing a transition on a workflow instance."""
    workflow_instance_id: UUID
    event: str
    input: Optional[strawberry.scalars.JSON] = None


async def _resolve_workflow_definition_id(session, tenant_id: UUID, workflow_name: str) -> UUID:
    """Resolve workflow definition by name; ensure sales_order exists for tenant."""
    wf = await get_workflow_definition(session, tenant_id, workflow_name, active_only=True)
    if not wf and workflow_name == "sales_order":
        wf = await ensure_sales_order_workflow(session, tenant_id)
    if not wf:
        raise WorkflowEngineError(f"Workflow definition not found: {workflow_name}")
    return wf.id


async def start_workflow_mutation(
    root: object,
    info: Info,
    input: StartWorkflowInput,
) -> WorkflowInstanceType:
    """
    Start a workflow on an entity (e.g. sales_order on a transaction/order).
    Requires workflow.start permission. Tenant from context.
    """
    current_user = info.context.get("current_user")
    require_permission(current_user, Permission.WORKFLOW_START)

    tenant_id = get_tenant_id()
    if not tenant_id:
        raise WorkflowEngineError("Tenant required. Set X-Tenant-Slug or X-Tenant-ID header.")

    factory = get_async_session_factory()
    async with factory() as session:
        try:
            wf_def_id = await _resolve_workflow_definition_id(
                session, tenant_id, input.workflow_name
            )
            payload = dict(input.input) if input.input else None
            instance = await start_workflow(
                session,
                tenant_id=tenant_id,
                workflow_definition_id=wf_def_id,
                entity_type=input.entity_type,
                entity_id=input.entity_id,
                context=payload,
            )
            await session.commit()
            return _workflow_instance_to_type(instance)
        except WorkflowEngineError:
            await session.rollback()
            raise


async def fire_transition_mutation(
    root: object,
    info: Info,
    input: FireTransitionInput,
) -> WorkflowInstanceType:
    """
    Fire a transition event on a workflow instance.
    Requires workflow.fire permission. Validates guards, runs actions, records history.
    """
    current_user = info.context.get("current_user")
    require_permission(current_user, Permission.WORKFLOW_FIRE)

    tenant_id = get_tenant_id()
    if not tenant_id:
        raise WorkflowEngineError("Tenant required. Set X-Tenant-Slug or X-Tenant-ID header.")

    factory = get_async_session_factory()
    async with factory() as session:
        try:
            instance = await fire_transition(
                session,
                instance_id=input.workflow_instance_id,
                event=input.event,
                payload=dict(input.input) if input.input else None,
                actor_id=None,
                actor_roles=None,
            )
            await session.commit()
            return _workflow_instance_to_type(instance)
        except WorkflowEngineError:
            await session.rollback()
            raise
