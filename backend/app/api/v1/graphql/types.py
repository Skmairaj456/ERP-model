"""
PP ERP — Strawberry GraphQL types (unified data layer).
Maps ORM models to GraphQL; used for Business Graph queries.
"""
import strawberry
from strawberry.scalars import JSON
from uuid import UUID
from typing import Optional
from decimal import Decimal
from datetime import date, datetime


@strawberry.type
class TenantType:
    id: UUID
    slug: str
    name: str
    plan: str
    settings: Optional[JSON] = None
    created_at: datetime
    updated_at: datetime


@strawberry.type
class PartyType:
    id: UUID
    tenant_id: UUID
    type: str
    name: str
    legal_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[JSON] = None
    gstin: Optional[str] = None
    pan: Optional[str] = None
    tax_status: Optional[str] = None
    metadata: Optional[JSON] = None
    created_at: datetime
    updated_at: datetime


@strawberry.type
class TransactionLineType:
    id: UUID
    transaction_id: UUID
    tenant_id: UUID
    sequence: int
    type: str
    product_id: Optional[UUID] = None
    description: Optional[str] = None
    quantity: Decimal
    unit: str
    unit_price: Decimal
    amount: Decimal
    tax_code: Optional[str] = None
    metadata: Optional[JSON] = None


@strawberry.type
class TransactionType:
    id: UUID
    tenant_id: UUID
    org_id: Optional[UUID] = None
    type: str
    number: str
    party_id: Optional[UUID] = None
    date: date
    due_date: Optional[date] = None
    status: str
    workflow_instance_id: Optional[UUID] = None
    currency: str
    total_amount: Decimal
    tax_amount: Decimal
    metadata: Optional[JSON] = None
    created_at: datetime
    updated_at: datetime
    lines: list[TransactionLineType] = strawberry.field(default_factory=list)


@strawberry.type
class ProductType:
    id: UUID
    tenant_id: UUID
    sku: str
    name: str
    type: str
    unit: str
    default_price: Optional[Decimal] = None
    tax_code: Optional[str] = None
    metadata: Optional[JSON] = None
    created_at: datetime
    updated_at: datetime


@strawberry.type
class WorkflowDefinitionType:
    id: UUID
    tenant_id: UUID
    key: str
    name: str
    version: int
    definition: JSON
    is_active: bool
    created_at: datetime
    updated_at: datetime


@strawberry.type
class WorkflowInstanceType:
    id: UUID
    tenant_id: UUID
    workflow_definition_id: UUID
    entity_type: str
    entity_id: UUID
    current_state: str
    context: Optional[JSON] = None
    started_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime] = None


@strawberry.type
class WorkflowInstanceHistoryType:
    """Single history entry for a workflow transition (audit trail)."""
    id: UUID
    workflow_instance_id: UUID
    from_state: str
    to_state: str
    event: str
    actor_id: Optional[UUID] = None
    created_at: datetime
