"""
PP ERP — Demand forecast service (baseline).
Uses moving average or exponential smoothing; no external ML deps for V1.
"""
from datetime import date, timedelta
from uuid import UUID
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.inventory.schemas import (
    DemandForecastRequest,
    DemandForecastResponse,
    ForecastPoint,
)
from app.ai.inventory.data import get_combined_demand_series


def _moving_average(values: list[float], window: int) -> float:
    if not values or window <= 0:
        return 0.0
    window = min(window, len(values))
    return sum(values[-window:]) / window


def _daily_from_series(series: list[tuple[date, float]], default: float = 0.0) -> dict[date, float]:
    return dict(series) if series else {}


async def forecast_demand(
    session: AsyncSession,
    request: DemandForecastRequest,
) -> DemandForecastResponse:
    """
    Produce a demand forecast for the given product (and optional warehouse).
    Baseline: historical demand series → moving average (7-day) as daily rate → extend over horizon.
    """
    to_date = date.today()
    from_date = to_date - timedelta(days=min(365, request.horizon_days * 3))
    series = await get_combined_demand_series(
        session,
        request.tenant_id,
        request.product_id,
        request.warehouse_id,
        from_date=from_date,
        to_date=to_date,
    )
    daily = _daily_from_series(series)
    if not daily:
        # No history: zero forecast
        points = [
            ForecastPoint(
                date=to_date + timedelta(days=i),
                point_forecast=0.0,
                lower_bound=0.0,
                upper_bound=0.0,
            )
            for i in range(1, request.horizon_days + 1)
        ]
        return DemandForecastResponse(
            tenant_id=request.tenant_id,
            product_id=request.product_id,
            warehouse_id=request.warehouse_id,
            horizon_days=request.horizon_days,
            points=points,
            model_id="moving_avg_7",
        )
    # Sort by date and take last N days for moving avg
    sorted_dates = sorted(daily.keys())
    values = [daily[d] for d in sorted_dates]
    window = min(7, len(values))
    avg_daily = _moving_average(values, window)
    # Simple interval: ±20% for illustration
    low = max(0.0, avg_daily * 0.8)
    high = avg_daily * 1.2
    points = []
    for i in range(1, request.horizon_days + 1):
        d = to_date + timedelta(days=i)
        points.append(
            ForecastPoint(
                date=d,
                point_forecast=round(avg_daily, 4),
                lower_bound=round(low, 4),
                upper_bound=round(high, 4),
            )
        )
    return DemandForecastResponse(
        tenant_id=request.tenant_id,
        product_id=request.product_id,
        warehouse_id=request.warehouse_id,
        horizon_days=request.horizon_days,
        points=points,
        model_id="moving_avg_7",
    )
