# PP ERP — AI Services for Inventory Forecasting

## 1. Goals

- **Demand forecast**: Predict consumption (units) per product (and optionally per warehouse) over a horizon (e.g. next 7, 30, 90 days).
- **Reorder recommendations**: When to reorder and how much (reorder point, safety stock, economic order quantity).
- **Anomaly detection**: Flag unusual demand spikes/drops or stock levels for review.
- **Tenant isolation**: All inputs and outputs scoped by `tenant_id`; models can be per-tenant or shared with tenant features.

---

## 2. Data Sources (Unified Data Model)

| Source | Use | Key fields |
|--------|-----|------------|
| **StockMovement** | Demand (out), supply (in), transfers | tenant_id, product_id, warehouse_id, type (in/out/transfer/adjustment), quantity, created_at |
| **Transaction + TransactionLine** | Sales demand (invoices, orders) | transaction.type (order/invoice), transaction_line.product_id, quantity, transaction.date |
| **Stock** | Current levels | tenant_id, product_id, warehouse_id, quantity, reserved_quantity |
| **Product** | Master data | sku, name, unit; optional lead_time_days, min_stock, reorder_point (if stored) |

**Demand series**: Aggregate `StockMovement` (type=out) and/or invoice/order lines by (tenant_id, product_id, [warehouse_id], date) → daily or weekly quantities. Optionally include transfers-out per warehouse.

---

## 3. Architecture (High Level)

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  API Layer (FastAPI / GraphQL)                                               │
│  GET /api/v1/ai/forecast, /recommendations, /anomalies                        │
│  or GraphQL: inventoryForecast(tenantId, productId, horizon)                  │
└─────────────────────────────────────────────────────────────────────────────┘
                                        │
┌───────────────────────────────────────┴─────────────────────────────────────┐
│  AI Services (Python)                                                        │
│  ┌─────────────────┐  ┌─────────────────────┐  ┌─────────────────────────┐  │
│  │ DemandForecast  │  │ ReorderRecommendation│  │ AnomalyDetection        │  │
│  │ Service         │  │ Service              │  │ Service                 │  │
│  └────────┬────────┘  └──────────┬──────────┘  └────────────┬──────────────┘  │
│           │                      │                          │                 │
│  ┌────────┴──────────────────────┴──────────────────────────┴──────────────┐  │
│  │  Feature Store / Time-Series Store (ClickHouse or PostgreSQL aggregates)   │  │
│  │  demand_daily(tenant_id, product_id, warehouse_id?, date, quantity)        │  │
│  └───────────────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────────────┘
                                        │
┌───────────────────────────────────────┴─────────────────────────────────────┐
│  Data Layer                                                                   │
│  PostgreSQL (Transaction, TransactionLine, StockMovement, Stock, Product)    │
│  + Events (StockMovementCreated, InvoiceCreated → sync to analytics)         │
└─────────────────────────────────────────────────────────────────────────────┘
```

- **Sync path**: ETL (scheduled or event-driven) aggregates movements/transactions into a time-series store (e.g. ClickHouse `demand_daily`).
- **Forecast path**: Read time series → run model (batch or on-demand) → return forecast and optionally cache.
- **Recommendations**: Use forecast + current stock + lead time + (optional) min/reorder params → reorder point and suggested order qty.
- **Anomalies**: Compare recent demand or stock levels to expected (forecast or historical distribution) → emit alerts.

---

## 4. Service Contracts (Design)

### 4.1 Demand Forecast Service

**Inputs**

- `tenant_id`, `product_id`, optional `warehouse_id`
- `horizon_days` (e.g. 7, 30, 90)
- Optional: `aggregation` (daily | weekly)

**Outputs**

- List of `(date, point_forecast, lower_bound, upper_bound)` for the horizon.
- Optional: model_id, metric (e.g. MAE) for transparency.

**Logic (conceptual)**

- Load historical demand series from store (or derive from StockMovement/transactions).
- Run baseline model (e.g. moving average, exponential smoothing); optionally Prophet/ARIMA/ML.
- Return point forecast and optional intervals.

### 4.2 Reorder Recommendation Service

**Inputs**

- `tenant_id`, `product_id`, optional `warehouse_id`
- Optional overrides: `lead_time_days`, `min_stock`, `reorder_point`, `service_level`

**Outputs**

- `reorder_point`, `suggested_order_quantity`, `current_stock`, `days_until_stockout` (optional), `reason` (e.g. "below reorder point", "forecast-based").

**Logic (conceptual)**

- Current stock from `Stock`; demand forecast from Demand Forecast Service; lead time from Product or default.
- Reorder point = f(forecast demand over lead time, safety stock).
- Suggested order qty = max(0, reorder_point - current_stock) or EOQ-based.

### 4.3 Anomaly Detection Service

**Inputs**

- `tenant_id`, optional `product_id`, `warehouse_id`
- `window_days` (e.g. 7, 30)

**Outputs**

- List of `(product_id, warehouse_id?, type, severity, message, date)`.
- Types: e.g. demand_spike, demand_drop, low_stock, overstock.

**Logic (conceptual)**

- Compare recent demand or stock to forecast or historical stats; flag if beyond threshold (e.g. z-score or percentile).

---

## 5. Data Pipeline (Time-Series Prep)

1. **Source**: PostgreSQL — `stock_movement` (type=out for demand), `transaction` + `transaction_line` (invoices/orders).
2. **Aggregate**: Per (tenant_id, product_id, date) or (tenant_id, product_id, warehouse_id, date) → sum(quantity) as demand.
3. **Sink**: ClickHouse table `demand_daily` (or PostgreSQL materialized view) for fast, tenant-scoped reads.
4. **Refresh**: Scheduled (e.g. nightly) or event-driven (on StockMovementCreated / InvoiceCreated) with idempotent upsert.

**Example schema (ClickHouse)**

```sql
CREATE TABLE demand_daily (
  tenant_id UUID,
  product_id UUID,
  warehouse_id UUID NULL,
  date Date,
  quantity Float64,
  source Enum8('movement' = 1, 'invoice' = 2, 'order' = 3)
) ENGINE = MergeTree()
PARTITION BY toYYYYMM(date)
ORDER BY (tenant_id, product_id, warehouse_id, date);
```

---

## 6. Model Strategy (V1)

- **Baseline**: Simple, interpretable methods first.
  - **Demand**: Moving average (e.g. 7/30 days) or exponential smoothing (Holt-Winters if seasonality needed).
  - **Reorder point**: Safety stock = z * sqrt(lead_time) * demand_std; reorder_point = lead_time * daily_demand_avg + safety_stock.
  - **Anomaly**: Z-score or IQR on recent demand vs historical mean/std.
- **V2**: Add Prophet/ARIMA for seasonality; optional ML (e.g. LightGBM) with features (day of week, promo, product category).
- **Evaluation**: Holdout period; MAE/MAPE for forecast; precision/recall for anomalies if labeled.

---

## 7. API Surface (REST)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/ai/inventory/forecast` | GET | Query params: product_id, warehouse_id?, horizon_days, aggregation. Returns time series. |
| `/api/v1/ai/inventory/recommendations` | GET | Query params: product_id?, warehouse_id?. Returns list of reorder recommendations. |
| `/api/v1/ai/inventory/anomalies` | GET | Query params: product_id?, warehouse_id?, window_days. Returns list of anomalies. |
| `/api/v1/ai/inventory/sync` | POST | Internal/admin: trigger ETL to refresh demand_daily (or idempotent job). |

All endpoints require tenant (X-Tenant-Slug / X-Tenant-ID) and scope by tenant_id.

---

## 8. Integration with Workflow and Events

- **Workflow**: "Low stock" or "Reorder recommended" can drive workflow states or tasks (e.g. create purchase order suggestion).
- **Events**: Publish `DemandForecastGenerated`, `ReorderRecommended`, `InventoryAnomalyDetected` for audit, UI, or downstream automation.
- **GraphQL**: Expose forecast and recommendations on Product or Inventory type so UI shows "forecasted demand" and "suggested order" next to current stock.

---

## 9. Tenant and Security

- All reads/writes keyed by `tenant_id`; no cross-tenant data in models or cache.
- AI endpoints use same tenant resolution (middleware + require_tenant) as rest of API.
- Model artifacts (if persisted) namespaced by tenant_id or tenant_id in feature store.

---

## 10. Implementation Phases

| Phase | Deliverable |
|-------|-------------|
| **1** | Demand aggregation ETL: StockMovement + TransactionLine → demand_daily (PostgreSQL or ClickHouse). |
| **2** | Demand Forecast Service: baseline (moving avg / exponential smoothing), API + tenant scope. |
| **3** | Reorder Recommendation Service: reorder point + suggested qty, API. |
| **4** | Anomaly Detection Service: demand/stock anomalies, API. |
| **5** | GraphQL types and resolvers for forecast and recommendations; optional events. |
| **6** | Optional: ClickHouse migration, Prophet/ML models, scheduled jobs. |

---

## 11. Implemented Code (Backend)

| Module | Purpose |
|--------|---------|
| **app/ai/inventory/schemas.py** | Pydantic request/response: DemandForecastRequest/Response, ReorderRecommendation(s), InventoryAnomaly, AnomaliesRequest/Response. |
| **app/ai/inventory/data.py** | `get_demand_series_from_movements`, `get_demand_series_from_invoices`, `get_combined_demand_series` — aggregate demand from StockMovement and TransactionLine by (tenant, product, date). |
| **app/ai/inventory/forecast.py** | `forecast_demand`: baseline 7-day moving average over horizon; returns ForecastPoint list. |
| **app/ai/inventory/reorder.py** | `get_reorder_recommendations`: reorder point = demand over lead time + safety stock (z√L·σ); suggested qty = shortfall; lead time from Product.metadata or default 7 days. |
| **app/ai/inventory/anomaly.py** | `detect_anomalies`: z-score demand spike/drop; low/over stock by days-of-cover vs thresholds. |
| **app/ai/inventory/service.py** | Facade: get_demand_forecast, get_reorder_recommendations_for_tenant, get_anomalies_for_tenant. |
| **app/api/v1/rest/routes/ai_inventory.py** | REST: GET `/api/v1/ai/inventory/forecast`, `/recommendations`, `/anomalies` (tenant from header). |

All AI endpoints require tenant (X-Tenant-Slug / X-Tenant-ID) and scope data by tenant_id.
