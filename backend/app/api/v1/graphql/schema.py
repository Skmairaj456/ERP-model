"""
PP ERP — Strawberry GraphQL schema (unified data access).
Exposes Tenant, Party, Transaction, Product, Workflow for Business Graph.
"""
import strawberry
from typing import Optional

from app.api.v1.graphql.types import (
    TenantType,
    PartyType as PartyGraphType,
    TransactionType as TransactionGraphType,
    ProductType as ProductGraphType,
    WorkflowDefinitionType,
    WorkflowInstanceType,
)
from app.api.v1.graphql.queries import (
    get_tenant,
    get_tenants,
    get_party,
    get_parties,
    get_transaction,
    get_transactions,
    get_product,
    get_products,
    get_workflow_definitions,
    get_workflow_instance,
)


@strawberry.type
class Query:
    """Unified GraphQL query root."""

    # Tenant
    tenant: Optional[TenantType] = strawberry.field(resolver=get_tenant)
    tenants: list[TenantType] = strawberry.field(resolver=get_tenants)

    # Party (unified actor)
    party: Optional[PartyGraphType] = strawberry.field(resolver=get_party)
    parties: list[PartyGraphType] = strawberry.field(resolver=get_parties)

    # Transaction (unified document)
    transaction: Optional[TransactionGraphType] = strawberry.field(resolver=get_transaction)
    transactions: list[TransactionGraphType] = strawberry.field(resolver=get_transactions)

    # Product
    product: Optional[ProductGraphType] = strawberry.field(resolver=get_product)
    products: list[ProductGraphType] = strawberry.field(resolver=get_products)

    # Workflow
    workflow_definitions: list[WorkflowDefinitionType] = strawberry.field(
        resolver=get_workflow_definitions
    )
    workflow_instance: Optional[WorkflowInstanceType] = strawberry.field(
        resolver=get_workflow_instance
    )


# Schema instance (used by FastAPI GraphQL router)
schema = strawberry.Schema(query=Query)
