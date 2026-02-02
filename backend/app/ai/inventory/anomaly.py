"""
PP ERP — Inventory anomaly detection (baseline).
Flags demand spikes/drops and low/over stock using simple stats (z-score / thresholds).
"""
from datetime import date, timedelta
from uuid import UUID
from typing import Optional
import math

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.db.models import Stock, Product
from app.ai.inventory.schemas import (
    InventoryAnomaly,
    AnomaliesRequest,
    AnomaliesResponse,
)
from app.ai.inventory.data import get_combined_demand_series


def _mean_std(values: list[float]) -> tuple[float, float]:
    if not values:
        return 0.0, 0.0
    n = len(values)
    mean = sum(values) / n
    variance = sum((x - mean) ** 2 for x in values) / n
    std = math.sqrt(variance) if variance > 0 else 0.0
    return mean, std


def _z_score(value: float, mean: float, std: float) -> float:
    if std <= 0:
        return 0.0
    return (value - mean) / std


async def detect_anomalies(
    session: AsyncSession,
    request: AnomaliesRequest,
) -> AnomaliesResponse:
    """
    Detect demand and stock anomalies for the tenant (optional product/warehouse filter).
    Baseline: z-score on recent demand vs historical; low/over stock vs simple threshold.
    """
    to_date = date.today()
    from_date = to_date - timedelta(days=request.window_days * 2)
    anomalies: list[InventoryAnomaly] = []

    # Resolve products
    if request.product_id:
        product_ids = [request.product_id]
    else:
        result = await session.execute(
            select(Stock.product_id)
            .where(Stock.tenant_id == request.tenant_id)
            .distinct()
        )
        product_ids = [r[0] for r in result.all()]

    for product_id in product_ids:
        series = await get_combined_demand_series(
            session,
            request.tenant_id,
            product_id,
            request.warehouse_id,
            from_date=from_date,
            to_date=to_date,
        )
        if not series:
            continue
        values = [qty for _, qty in series]
        mean, std = _mean_std(values)
        # Last N days demand
        recent = values[-request.window_days:] if len(values) >= request.window_days else values
        recent_avg = sum(recent) / len(recent) if recent else 0.0
        # Demand spike/drop (z-score of recent avg vs historical)
        if std > 0:
            z = _z_score(recent_avg, mean, std)
            if z > 2.0:
                anomalies.append(
                    InventoryAnomaly(
                        product_id=product_id,
                        warehouse_id=request.warehouse_id,
                        type="demand_spike",
                        severity="high" if z > 3.0 else "medium",
                        message=f"Recent demand {recent_avg:.1f} is well above historical mean {mean:.1f}",
                        date=to_date,
                        value=recent_avg,
                        expected_value=mean,
                    )
                )
            elif z < -2.0:
                anomalies.append(
                    InventoryAnomaly(
                        product_id=product_id,
                        warehouse_id=request.warehouse_id,
                        type="demand_drop",
                        severity="high" if z < -3.0 else "medium",
                        message=f"Recent demand {recent_avg:.1f} is well below historical mean {mean:.1f}",
                        date=to_date,
                        value=recent_avg,
                        expected_value=mean,
                    )
                )

        # Stock level: low / over (simplified: compare current stock to 7-day demand)
        q = select(Stock).where(
            Stock.tenant_id == request.tenant_id,
            Stock.product_id == product_id,
        )
        if request.warehouse_id:
            q = q.where(Stock.warehouse_id == request.warehouse_id)
        result = await session.execute(q)
        stocks = result.scalars().all()
        current = sum(float(s.quantity) for s in stocks)
        daily_avg = mean  # use full-window mean as daily rate
        days_cover = (current / daily_avg) if daily_avg > 0 else 999
        if days_cover < 3 and current < 100:  # arbitrary low-stock rule
            anomalies.append(
                InventoryAnomaly(
                    product_id=product_id,
                    warehouse_id=request.warehouse_id,
                    type="low_stock",
                    severity="high" if days_cover < 1 else "medium",
                    message=f"Current stock {current:.1f} covers ~{days_cover:.1f} days of demand",
                    date=to_date,
                    value=current,
                    expected_value=daily_avg * 7,
                )
            )
        if daily_avg > 0 and days_cover > 90:
            anomalies.append(
                InventoryAnomaly(
                    product_id=product_id,
                    warehouse_id=request.warehouse_id,
                    type="overstock",
                    severity="low",
                    message=f"Current stock covers ~{days_cover:.0f} days; consider reducing orders",
                    date=to_date,
                    value=current,
                    expected_value=daily_avg * 30,
                )
            )

    return AnomaliesResponse(
        tenant_id=request.tenant_id,
        anomalies=anomalies,
    )
