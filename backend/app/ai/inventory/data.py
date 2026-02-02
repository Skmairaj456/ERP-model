"""
PP ERP — Demand series aggregation from unified data model.
Builds (date, quantity) series from StockMovement and optionally TransactionLine for forecasting.
"""
from collections import defaultdict
from datetime import date, timedelta
from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.db.models.transaction import Transaction, TransactionLine
from app.infrastructure.db.models import StockMovement
from app.domain.shared.enums import TransactionType, StockMovementType


async def get_demand_series_from_movements(
    session: AsyncSession,
    tenant_id: UUID,
    product_id: UUID,
    warehouse_id: UUID | None = None,
    from_date: date | None = None,
    to_date: date | None = None,
) -> list[tuple[date, float]]:
    """
    Aggregate StockMovement (type=out) by date for (tenant, product, optional warehouse).
    Returns list of (date, quantity) sorted by date.
    """
    q = (
        select(
            func.date(StockMovement.created_at).label("d"),
            func.coalesce(func.sum(StockMovement.quantity), 0).label("qty"),
        )
        .where(
            StockMovement.tenant_id == tenant_id,
            StockMovement.product_id == product_id,
            StockMovement.type == StockMovementType.OUT.value,
        )
        .group_by(func.date(StockMovement.created_at))
    )
    if warehouse_id:
        q = q.where(StockMovement.warehouse_id == warehouse_id)
    if from_date:
        q = q.where(StockMovement.created_at >= from_date)
    if to_date:
        q = q.where(StockMovement.created_at <= to_date)
    result = await session.execute(q)
    rows = result.all()
    return [(r.d, float(r.qty)) for r in rows]


async def get_demand_series_from_invoices(
    session: AsyncSession,
    tenant_id: UUID,
    product_id: UUID,
    warehouse_id: UUID | None = None,
    from_date: date | None = None,
    to_date: date | None = None,
) -> list[tuple[date, float]]:
    """
    Aggregate invoice/order line quantities by transaction date for (tenant, product).
    warehouse_id is ignored (transactions are not warehouse-scoped in core model).
    Returns list of (date, quantity) sorted by date.
    """
    q = (
        select(
            Transaction.date.label("d"),
            func.coalesce(func.sum(TransactionLine.quantity), 0).label("qty"),
        )
        .join(TransactionLine, TransactionLine.transaction_id == Transaction.id)
        .where(
            Transaction.tenant_id == tenant_id,
            TransactionLine.product_id == product_id,
            Transaction.type.in_([TransactionType.INVOICE.value, TransactionType.ORDER.value]),
        )
        .group_by(Transaction.date)
    )
    if from_date:
        q = q.where(Transaction.date >= from_date)
    if to_date:
        q = q.where(Transaction.date <= to_date)
    result = await session.execute(q)
    rows = result.all()
    return [(r.d, float(r.qty)) for r in rows]


async def get_combined_demand_series(
    session: AsyncSession,
    tenant_id: UUID,
    product_id: UUID,
    warehouse_id: UUID | None = None,
    from_date: date | None = None,
    to_date: date | None = None,
    use_movements: bool = True,
    use_invoices: bool = True,
) -> list[tuple[date, float]]:
    """
    Combine demand from movements (out) and invoice/order lines.
    Aggregates by date and returns sorted (date, quantity).
    """
    by_date: dict[date, float] = defaultdict(float)
    if use_movements:
        for d, qty in await get_demand_series_from_movements(
            session, tenant_id, product_id, warehouse_id, from_date, to_date
        ):
            by_date[d] += qty
    if use_invoices:
        for d, qty in await get_demand_series_from_invoices(
            session, tenant_id, product_id, None, from_date, to_date
        ):
            by_date[d] += qty
    return sorted(by_date.items())
