"""
PP ERP — AI inventory REST routes (forecast, recommendations, anomalies).
Tenant-scoped; require X-Tenant-Slug or X-Tenant-ID.
"""
from uuid import UUID
from typing import Optional

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_db, require_tenant
from app.infrastructure.db.models.tenant import Tenant
from app.ai.inventory.schemas import (
    DemandForecastResponse,
    ReorderRecommendationsResponse,
    AnomaliesResponse,
)
from app.ai.inventory.service import (
    get_demand_forecast,
    get_reorder_recommendations_for_tenant,
    get_anomalies_for_tenant,
)

router = APIRouter(prefix="/ai/inventory", tags=["ai-inventory"])


@router.get("/forecast", response_model=DemandForecastResponse)
async def forecast(
    product_id: UUID = Query(...),
    warehouse_id: Optional[UUID] = Query(None),
    horizon_days: int = Query(30, ge=1, le=365),
    aggregation: str = Query("daily", pattern="^(daily|weekly)$"),
    tenant: Tenant = Depends(require_tenant),
    session: AsyncSession = Depends(get_db),
) -> DemandForecastResponse:
    """Demand forecast for a product (and optional warehouse) over horizon_days."""
    return await get_demand_forecast(
        session,
        tenant_id=tenant.id,
        product_id=product_id,
        warehouse_id=warehouse_id,
        horizon_days=horizon_days,
        aggregation=aggregation,
    )


@router.get("/recommendations", response_model=ReorderRecommendationsResponse)
async def recommendations(
    product_id: Optional[UUID] = Query(None),
    warehouse_id: Optional[UUID] = Query(None),
    tenant: Tenant = Depends(require_tenant),
    session: AsyncSession = Depends(get_db),
) -> ReorderRecommendationsResponse:
    """Reorder recommendations for tenant (optional product/warehouse filter)."""
    return await get_reorder_recommendations_for_tenant(
        session,
        tenant_id=tenant.id,
        product_id=product_id,
        warehouse_id=warehouse_id,
    )


@router.get("/anomalies", response_model=AnomaliesResponse)
async def anomalies(
    product_id: Optional[UUID] = Query(None),
    warehouse_id: Optional[UUID] = Query(None),
    window_days: int = Query(30, ge=1, le=365),
    tenant: Tenant = Depends(require_tenant),
    session: AsyncSession = Depends(get_db),
) -> AnomaliesResponse:
    """Inventory anomalies (demand spike/drop, low/over stock) for tenant."""
    return await get_anomalies_for_tenant(
        session,
        tenant_id=tenant.id,
        product_id=product_id,
        warehouse_id=warehouse_id,
        window_days=window_days,
    )
