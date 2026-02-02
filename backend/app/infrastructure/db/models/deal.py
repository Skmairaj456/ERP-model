"""Deal (opportunity) — linked to Party, Pipeline, optional Quote/Order."""
from datetime import date, datetime
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import String, ForeignKey, Date, Numeric, DateTime
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.db.base import Base, TenantMixin, AuditMixin


class Deal(Base, TenantMixin, AuditMixin):
    __tablename__ = "deal"

    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    party_id: Mapped[UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("party.id", ondelete="SET NULL"),
        nullable=True,
    )
    pipeline_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("pipeline.id", ondelete="CASCADE"),
        nullable=False,
    )
    pipeline_stage_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("pipeline_stage.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    value: Mapped[Decimal] = mapped_column(
        Numeric(18, 2),
        nullable=False,
        default=Decimal("0"),
    )
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="INR")
    expected_close_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    closed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    source_transaction_id: Mapped[UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("transaction.id", ondelete="SET NULL"),
        nullable=True,
    )
    assigned_to_id: Mapped[UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("party.id", ondelete="SET NULL"),
        nullable=True,
    )
    metadata_: Mapped[dict | None] = mapped_column("metadata", JSONB, nullable=True)
