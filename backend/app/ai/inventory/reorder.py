"""
PP ERP — Reorder recommendation service.
Uses current stock, demand forecast, and lead time to suggest reorder point and order quantity.
"""
from uuid import UUID
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.db.models import Stock, Product
from app.ai.inventory.schemas import (
    ReorderRecommendation,
    ReorderRecommendationsRequest,
    ReorderRecommendationsResponse,
)
from app.ai.inventory.data import get_combined_demand_series
from app.ai.inventory.forecast import forecast_demand
from app.ai.inventory.schemas import DemandForecastRequest


# Defaults when not on Product
DEFAULT_LEAD_TIME_DAYS = 7
DEFAULT_SERVICE_LEVEL_Z = 1.65  # ~95%


def _moving_avg_and_std(values: list[float], window: int) -> tuple[float, float]:
    if not values or window <= 0:
        return 0.0, 0.0
    import math
    window = min(window, len(values))
    subset = values[-window:]
    n = len(subset)
    mean = sum(subset) / n
    variance = sum((x - mean) ** 2 for x in subset) / n if n > 0 else 0.0
    std = math.sqrt(variance)
    return mean, std


async def get_reorder_recommendations(
    session: AsyncSession,
    request: ReorderRecommendationsRequest,
) -> ReorderRecommendationsResponse:
    """
    For each (product, warehouse) in scope: compute current stock, forecast demand,
    reorder point, and suggested order quantity. Returns list of recommendations.
    """
    # Resolve products: single product or all products with stock for tenant
    if request.product_id:
        product_ids = [request.product_id]
    else:
        result = await session.execute(
            select(Stock.product_id)
            .where(Stock.tenant_id == request.tenant_id)
            .distinct()
        )
        product_ids = [r[0] for r in result.all()]
    if not product_ids:
        return ReorderRecommendationsResponse(tenant_id=request.tenant_id, recommendations=[])

    recommendations = []
    for product_id in product_ids:
        rec = await _recommend_one(
            session,
            request.tenant_id,
            product_id,
            request.warehouse_id,
        )
        if rec:
            recommendations.append(rec)
    return ReorderRecommendationsResponse(
        tenant_id=request.tenant_id,
        recommendations=recommendations,
    )


async def _recommend_one(
    session: AsyncSession,
    tenant_id: UUID,
    product_id: UUID,
    warehouse_id: Optional[UUID] = None,
) -> Optional[ReorderRecommendation]:
    # Current stock
    q = select(Stock).where(
        Stock.tenant_id == tenant_id,
        Stock.product_id == product_id,
    )
    if warehouse_id:
        q = q.where(Stock.warehouse_id == warehouse_id)
    result = await session.execute(q)
    stocks = result.scalars().all()
    if not stocks:
        return None
    current = sum(float(s.quantity) for s in stocks)
    # Lead time: from Product metadata or default
    lead_time_days = DEFAULT_LEAD_TIME_DAYS
    prod_result = await session.execute(
        select(Product).where(
            Product.id == product_id,
            Product.tenant_id == tenant_id,
        )
    )
    prod = prod_result.scalar_one_or_none()
    if prod and prod.metadata_ and isinstance(prod.metadata_, dict):
        lead_time_days = prod.metadata_.get("lead_time_days", lead_time_days)
    # Demand series for last 30 days → daily avg and std
    from datetime import date, timedelta
    to_date = date.today()
    from_date = to_date - timedelta(days=60)
    series = await get_combined_demand_series(
        session, tenant_id, product_id, warehouse_id,
        from_date=from_date, to_date=to_date,
    )
    values = [qty for _, qty in series]
    daily_avg, daily_std = _moving_avg_and_std(values, 30)
    # Reorder point = demand during lead time + safety stock (z * sqrt(lead_time) * daily_std)
    import math
    demand_during_lead = daily_avg * lead_time_days
    safety_stock = DEFAULT_SERVICE_LEVEL_Z * math.sqrt(lead_time_days) * daily_std
    reorder_point = max(0.0, demand_during_lead + safety_stock)
    # Suggested order qty: if below reorder point, order up to reorder_point (simplified)
    shortfall = max(0.0, reorder_point - current)
    days_until_stockout = (current / daily_avg) if daily_avg > 0 else None
    reason = "below reorder point" if current < reorder_point else "forecast-based (above reorder point)"
    return ReorderRecommendation(
        product_id=product_id,
        warehouse_id=warehouse_id if stocks and len(stocks) == 1 else None,
        current_stock=round(current, 4),
        reorder_point=round(reorder_point, 4),
        suggested_order_quantity=round(shortfall, 4),
        days_until_stockout=round(days_until_stockout, 2) if days_until_stockout is not None else None,
        reason=reason,
        lead_time_days=lead_time_days,
    )
