"""PP ERP — Shared constants (e.g. demo mode)."""
from uuid import UUID

# Demo tenant ID when DB is unavailable; X-Tenant-Slug: acme is accepted
DEMO_TENANT_ID = UUID("00000000-0000-4000-8000-000000000001")
