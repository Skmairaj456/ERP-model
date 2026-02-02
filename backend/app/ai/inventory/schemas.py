"""
PP ERP — AI inventory forecasting: request/response schemas.
"""
from datetime import date
from uuid import UUID
from typing import Optional

from pydantic import BaseModel, Field


# --- Demand forecast ---
class ForecastPoint(BaseModel):
    date: date
    point_forecast: float = Field(..., description="Predicted quantity")
    lower_bound: Optional[float] = None
    upper_bound: Optional[float] = None


class DemandForecastRequest(BaseModel):
    tenant_id: UUID
    product_id: UUID
    warehouse_id: Optional[UUID] = None
    horizon_days: int = Field(30, ge=1, le=365)
    aggregation: str = Field("daily", pattern="^(daily|weekly)$")


class DemandForecastResponse(BaseModel):
    tenant_id: UUID
    product_id: UUID
    warehouse_id: Optional[UUID] = None
    horizon_days: int
    points: list[ForecastPoint] = Field(default_factory=list)
    model_id: Optional[str] = None
    metric_mae: Optional[float] = None


# --- Reorder recommendation ---
class ReorderRecommendation(BaseModel):
    product_id: UUID
    warehouse_id: Optional[UUID] = None
    current_stock: float
    reorder_point: float
    suggested_order_quantity: float
    days_until_stockout: Optional[float] = None
    reason: str = Field(..., description="e.g. below reorder point, forecast-based")
    lead_time_days: Optional[int] = None


class ReorderRecommendationsRequest(BaseModel):
    tenant_id: UUID
    product_id: Optional[UUID] = None
    warehouse_id: Optional[UUID] = None


class ReorderRecommendationsResponse(BaseModel):
    tenant_id: UUID
    recommendations: list[ReorderRecommendation] = Field(default_factory=list)


# --- Anomaly ---
class InventoryAnomaly(BaseModel):
    product_id: UUID
    warehouse_id: Optional[UUID] = None
    type: str = Field(..., description="e.g. demand_spike, demand_drop, low_stock, overstock")
    severity: str = Field(..., pattern="^(low|medium|high)$")
    message: str
    date: date
    value: Optional[float] = None
    expected_value: Optional[float] = None


class AnomaliesRequest(BaseModel):
    tenant_id: UUID
    product_id: Optional[UUID] = None
    warehouse_id: Optional[UUID] = None
    window_days: int = Field(30, ge=1, le=365)


class AnomaliesResponse(BaseModel):
    tenant_id: UUID
    anomalies: list[InventoryAnomaly] = Field(default_factory=list)
