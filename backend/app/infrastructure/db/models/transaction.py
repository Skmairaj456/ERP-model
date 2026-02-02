"""Transaction and TransactionLine — unified document (invoice, order, bill, etc.)."""
from datetime import date, datetime
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import String, Numeric, ForeignKey, Date, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.domain.shared.enums import TransactionType, TransactionStatus, LineType
from app.infrastructure.db.base import Base, TenantMixin, AuditMixin


class Transaction(Base, TenantMixin, AuditMixin):
    __tablename__ = "transaction"

    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    org_id: Mapped[UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tenant.id", ondelete="SET NULL"),
        nullable=True,
    )
    type: Mapped[str] = mapped_column(
        SQLEnum(TransactionType),
        nullable=False,
        index=True,
    )
    number: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    party_id: Mapped[UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("party.id", ondelete="SET NULL"),
        nullable=True,
    )
    date: Mapped[date] = mapped_column(Date, nullable=False)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(
        SQLEnum(TransactionStatus),
        nullable=False,
        default=TransactionStatus.DRAFT.value,
        index=True,
    )
    workflow_instance_id: Mapped[UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("workflow_instance.id", ondelete="SET NULL"),
        nullable=True,
    )
    source_transaction_id: Mapped[UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("transaction.id", ondelete="SET NULL"),
        nullable=True,
    )
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="INR")
    total_amount: Mapped[Decimal] = mapped_column(
        Numeric(18, 2),
        nullable=False,
        default=Decimal("0"),
    )
    tax_amount: Mapped[Decimal] = mapped_column(
        Numeric(18, 2),
        nullable=False,
        default=Decimal("0"),
    )
    metadata_: Mapped[dict | None] = mapped_column("metadata", JSONB, nullable=True)

    lines: Mapped[list["TransactionLine"]] = relationship(
        "TransactionLine",
        back_populates="transaction",
        lazy="selectin",
        order_by="TransactionLine.sequence",
    )


class TransactionLine(Base, TenantMixin):
    __tablename__ = "transaction_line"

    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    transaction_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("transaction.id", ondelete="CASCADE"),
        nullable=False,
    )
    sequence: Mapped[int] = mapped_column(nullable=False, default=0)
    type: Mapped[str] = mapped_column(
        SQLEnum(LineType),
        nullable=False,
        default=LineType.ITEM.value,
    )
    product_id: Mapped[UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("product.id", ondelete="SET NULL"),
        nullable=True,
    )
    description: Mapped[str | None] = mapped_column(String(512), nullable=True)
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False, default=Decimal("1"))
    unit: Mapped[str] = mapped_column(String(16), nullable=False, default="pcs")
    unit_price: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False, default=Decimal("0"))
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False, default=Decimal("0"))
    tax_code: Mapped[str | None] = mapped_column(String(32), nullable=True)
    metadata_: Mapped[dict | None] = mapped_column("metadata", JSONB, nullable=True)

    transaction: Mapped["Transaction"] = relationship(
        "Transaction",
        back_populates="lines",
    )
