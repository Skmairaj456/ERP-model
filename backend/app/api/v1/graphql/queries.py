"""
PP ERP — GraphQL query resolvers.
Load from DB with tenant scope; return Strawberry types.
When DB is unavailable, return demo tenant(s) so the app still works.
"""
from uuid import UUID
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select
from strawberry.types import Info

# Cap list query size for safety (resolvers clamp user-provided limit to this)
MAX_PAGE_SIZE = 200

from app.api.v1.graphql.types import (
    TenantType,
    PartyType,
    TransactionType,
    TransactionLineType,
    ProductType,
    WorkflowDefinitionType,
    WorkflowInstanceType,
    WorkflowInstanceHistoryType,
)
from app.constants import DEMO_TENANT_ID as _DEMO_TENANT_ID
from app.infrastructure.db.session import get_async_session_factory, get_tenant_id, get_db_available
from app.infrastructure.db.models import (
    Tenant,
    Party,
    Transaction,
    TransactionLine,
    Product,
    WorkflowDefinition,
    WorkflowInstance,
    WorkflowInstanceHistory,
)
from app.application.workflow.service import get_allowed_events as get_allowed_events_service


def _tenant_to_type(row: Tenant) -> TenantType:
    return TenantType(
        id=row.id,
        slug=row.slug,
        name=row.name,
        plan=row.plan,
        settings=row.settings,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _party_to_type(row: Party) -> PartyType:
    return PartyType(
        id=row.id,
        tenant_id=row.tenant_id,
        type=row.type,
        name=row.name,
        legal_name=row.legal_name,
        email=row.email,
        phone=row.phone,
        address=row.address,
        gstin=row.gstin,
        pan=row.pan,
        tax_status=row.tax_status,
        metadata=row.metadata_,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _line_to_type(row: TransactionLine) -> TransactionLineType:
    return TransactionLineType(
        id=row.id,
        transaction_id=row.transaction_id,
        tenant_id=row.tenant_id,
        sequence=row.sequence,
        type=row.type,
        product_id=row.product_id,
        description=row.description,
        quantity=row.quantity,
        unit=row.unit,
        unit_price=row.unit_price,
        amount=row.amount,
        tax_code=row.tax_code,
        metadata=row.metadata_,
    )


def _transaction_to_type(row: Transaction) -> TransactionType:
    return TransactionType(
        id=row.id,
        tenant_id=row.tenant_id,
        org_id=row.org_id,
        type=row.type,
        number=row.number,
        party_id=row.party_id,
        date=row.date,
        due_date=row.due_date,
        status=row.status,
        workflow_instance_id=row.workflow_instance_id,
        currency=row.currency,
        total_amount=row.total_amount,
        tax_amount=row.tax_amount,
        metadata=row.metadata_,
        created_at=row.created_at,
        updated_at=row.updated_at,
        lines=[_line_to_type(l) for l in row.lines] if row.lines else [],
    )


def _product_to_type(row: Product) -> ProductType:
    return ProductType(
        id=row.id,
        tenant_id=row.tenant_id,
        sku=row.sku,
        name=row.name,
        type=row.type,
        unit=row.unit,
        default_price=row.default_price,
        tax_code=row.tax_code,
        metadata=row.metadata_,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _workflow_def_to_type(row: WorkflowDefinition) -> WorkflowDefinitionType:
    return WorkflowDefinitionType(
        id=row.id,
        tenant_id=row.tenant_id,
        key=row.key,
        name=row.name,
        version=row.version,
        definition=row.definition,
        is_active=row.is_active,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _workflow_inst_to_type(row: WorkflowInstance) -> WorkflowInstanceType:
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


def _history_to_type(row: WorkflowInstanceHistory) -> WorkflowInstanceHistoryType:
    return WorkflowInstanceHistoryType(
        id=row.id,
        workflow_instance_id=row.workflow_instance_id,
        from_state=row.from_state,
        to_state=row.to_state,
        event=row.event,
        actor_id=row.actor_id,
        created_at=row.created_at,
    )


async def get_tenant(
    info: Info,
    id: Optional[UUID] = None,
    slug: Optional[str] = None,
) -> Optional[TenantType]:
    factory = get_async_session_factory()
    async with factory() as session:
        q = select(Tenant)
        if id:
            q = q.where(Tenant.id == id)
        if slug:
            q = q.where(Tenant.slug == slug)
        result = await session.execute(q)
        row = result.scalar_one_or_none()
        return _tenant_to_type(row) if row else None


_UTC_NOW = datetime.now(timezone.utc)


async def get_tenants(info: Info) -> list[TenantType]:
    if not get_db_available():
        return [
            TenantType(
                id=_DEMO_TENANT_ID,
                slug="acme",
                name="Acme Inc",
                plan="starter",
                settings=None,
                created_at=_UTC_NOW,
                updated_at=_UTC_NOW,
            )
        ]
    factory = get_async_session_factory()
    async with factory() as session:
        result = await session.execute(select(Tenant))
        rows = result.scalars().all()
        return [_tenant_to_type(r) for r in rows]


async def get_party(
    info: Info,
    id: Optional[UUID] = None,
) -> Optional[PartyType]:
    tenant_id = get_tenant_id()
    factory = get_async_session_factory()
    async with factory() as session:
        q = select(Party)
        if id:
            q = q.where(Party.id == id)
        if tenant_id:
            q = q.where(Party.tenant_id == tenant_id)
        result = await session.execute(q)
        row = result.scalar_one_or_none()
        return _party_to_type(row) if row else None


async def get_parties(
    info: Info,
    limit: int = 50,
    offset: int = 0,
) -> list[PartyType]:
    limit = min(limit, MAX_PAGE_SIZE)
    tenant_id = get_tenant_id()
    factory = get_async_session_factory()
    async with factory() as session:
        q = select(Party)
        if tenant_id:
            q = q.where(Party.tenant_id == tenant_id)
        q = q.limit(limit).offset(offset)
        result = await session.execute(q)
        rows = result.scalars().all()
        return [_party_to_type(r) for r in rows]


async def get_transaction(
    info: Info,
    id: Optional[UUID] = None,
    number: Optional[str] = None,
) -> Optional[TransactionType]:
    tenant_id = get_tenant_id()
    factory = get_async_session_factory()
    async with factory() as session:
        q = select(Transaction)
        if id:
            q = q.where(Transaction.id == id)
        if number:
            q = q.where(Transaction.number == number)
        if tenant_id:
            q = q.where(Transaction.tenant_id == tenant_id)
        result = await session.execute(q)
        row = result.scalar_one_or_none()
        return _transaction_to_type(row) if row else None


async def get_transactions(
    info: Info,
    type: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
) -> list[TransactionType]:
    limit = min(limit, MAX_PAGE_SIZE)
    tenant_id = get_tenant_id()
    factory = get_async_session_factory()
    async with factory() as session:
        q = select(Transaction)
        if tenant_id:
            q = q.where(Transaction.tenant_id == tenant_id)
        if type:
            q = q.where(Transaction.type == type)
        if status:
            q = q.where(Transaction.status == status)
        q = q.limit(limit).offset(offset)
        result = await session.execute(q)
        rows = result.scalars().all()
        return [_transaction_to_type(r) for r in rows]


async def get_product(
    info: Info,
    id: Optional[UUID] = None,
    sku: Optional[str] = None,
) -> Optional[ProductType]:
    tenant_id = get_tenant_id()
    factory = get_async_session_factory()
    async with factory() as session:
        q = select(Product)
        if id:
            q = q.where(Product.id == id)
        if sku:
            q = q.where(Product.sku == sku)
        if tenant_id:
            q = q.where(Product.tenant_id == tenant_id)
        result = await session.execute(q)
        row = result.scalar_one_or_none()
        return _product_to_type(row) if row else None


async def get_products(
    info: Info,
    limit: int = 50,
    offset: int = 0,
) -> list[ProductType]:
    limit = min(limit, MAX_PAGE_SIZE)
    tenant_id = get_tenant_id()
    factory = get_async_session_factory()
    async with factory() as session:
        q = select(Product)
        if tenant_id:
            q = q.where(Product.tenant_id == tenant_id)
        q = q.limit(limit).offset(offset)
        result = await session.execute(q)
        rows = result.scalars().all()
        return [_product_to_type(r) for r in rows]


async def get_workflow_definitions(
    info: Info,
    key: Optional[str] = None,
    is_active: Optional[bool] = True,
) -> list[WorkflowDefinitionType]:
    tenant_id = get_tenant_id()
    factory = get_async_session_factory()
    async with factory() as session:
        q = select(WorkflowDefinition)
        if tenant_id:
            q = q.where(WorkflowDefinition.tenant_id == tenant_id)
        if key:
            q = q.where(WorkflowDefinition.key == key)
        if is_active is not None:
            q = q.where(WorkflowDefinition.is_active == is_active)
        result = await session.execute(q)
        rows = result.scalars().all()
        return [_workflow_def_to_type(r) for r in rows]


async def get_workflow_instance(
    info: Info,
    id: Optional[UUID] = None,
    entity_type: Optional[str] = None,
    entity_id: Optional[UUID] = None,
) -> Optional[WorkflowInstanceType]:
    tenant_id = get_tenant_id()
    factory = get_async_session_factory()
    async with factory() as session:
        q = select(WorkflowInstance)
        if id:
            q = q.where(WorkflowInstance.id == id)
        if entity_type and entity_id:
            q = q.where(
                WorkflowInstance.entity_type == entity_type,
                WorkflowInstance.entity_id == entity_id,
            )
        if tenant_id:
            q = q.where(WorkflowInstance.tenant_id == tenant_id)
        result = await session.execute(q)
        row = result.scalar_one_or_none()
        return _workflow_inst_to_type(row) if row else None


async def get_workflow_instance_history(
    info: Info,
    workflow_instance_id: UUID,
) -> list[WorkflowInstanceHistoryType]:
    """Return transition history for a workflow instance (audit trail)."""
    tenant_id = get_tenant_id()
    factory = get_async_session_factory()
    async with factory() as session:
        q = (
            select(WorkflowInstanceHistory)
            .where(
                WorkflowInstanceHistory.workflow_instance_id == workflow_instance_id,
            )
            .order_by(WorkflowInstanceHistory.created_at.asc())
        )
        if tenant_id:
            q = q.where(WorkflowInstanceHistory.tenant_id == tenant_id)
        result = await session.execute(q)
        rows = result.scalars().all()
        return [_history_to_type(r) for r in rows]


async def get_allowed_events(
    info: Info,
    workflow_instance_id: UUID,
) -> list[str]:
    """Return event names allowed from current workflow state (for UI / demo)."""
    tenant_id = get_tenant_id()
    factory = get_async_session_factory()
    async with factory() as session:
        return await get_allowed_events_service(
            session,
            workflow_instance_id,
            actor_roles=None,
            entity_snapshot=None,
        )
