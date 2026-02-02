"""
PP ERP — Inventory AI service facade.
Single entry point for forecast, reorder recommendations, and anomalies.
"""
from uuid import UUID
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.inventory.schemas import (
    DemandForecastRequest,
    DemandForecastResponse,
    ReorderRecommendationsRequest,
    ReorderRecommendationsResponse,
    AnomaliesRequest,
    AnomaliesResponse,
)
from app.ai.inventory.forecast import forecast_demand
from app.ai.inventory.reorder import get_reorder_recommendations
from app.ai.inventory.anomaly import detect_anomalies


async def get_demand_forecast(
    session: AsyncSession,
    tenant_id: UUID,
    product_id: UUID,
    warehouse_id: Optional[UUID] = None,
    horizon_days: int = 30,
    aggregation: str = "daily",
) -> DemandForecastResponse:
    """Convenience wrapper for forecast_demand."""
    req = DemandForecastRequest(
        tenant_id=tenant_id,
        product_id=product_id,
        warehouse_id=warehouse_id,
        horizon_days=horizon_days,
        aggregation=aggregation,
    )
    return await forecast_demand(session, req)


async def get_reorder_recommendations_for_tenant(
    session: AsyncSession,
    tenant_id: UUID,
    product_id: Optional[UUID] = None,
    warehouse_id: Optional[UUID] = None,
) -> ReorderRecommendationsResponse:
    """Convenience wrapper for get_reorder_recommendations."""
    req = ReorderRecommendationsRequest(
        tenant_id=tenant_id,
        product_id=product_id,
        warehouse_id=warehouse_id,
    )
    return await get_reorder_recommendations(session, req)


async def get_anomalies_for_tenant(
    session: AsyncSession,
    tenant_id: UUID,
    product_id: Optional[UUID] = None,
    warehouse_id: Optional[UUID] = None,
    window_days: int = 30,
) -> AnomaliesResponse:
    """Convenience wrapper for detect_anomalies."""
    req = AnomaliesRequest(
        tenant_id=tenant_id,
        product_id=product_id,
        warehouse_id=warehouse_id,
        window_days=window_days,
    )
    return await detect_anomalies(session, req)
