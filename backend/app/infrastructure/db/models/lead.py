"""Lead — pre-customer; converts to Party and optionally Deal."""
from datetime import datetime
from uuid import uuid4

from sqlalchemy import String, ForeignKey, DateTime, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import func

from app.domain.shared.enums import LeadStatus, LeadSource
from app.infrastructure.db.base import Base, TenantMixin, AuditMixin


class Lead(Base, TenantMixin, AuditMixin):
    __tablename__ = "lead"

    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    email: Mapped[str | None] = mapped_column(String(256), nullable=True, index=True)
    phone: Mapped[str | None] = mapped_column(String(64), nullable=True)
    company_name: Mapped[str | None] = mapped_column(String(256), nullable=True)
    source: Mapped[str] = mapped_column(
        SQLEnum(LeadSource),
        nullable=False,
        default=LeadSource.OTHER.value,
    )
    status: Mapped[str] = mapped_column(
        SQLEnum(LeadStatus),
        nullable=False,
        default=LeadStatus.NEW.value,
        index=True,
    )
    assigned_to_id: Mapped[UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("party.id", ondelete="SET NULL"),
        nullable=True,
    )
    converted_party_id: Mapped[UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("party.id", ondelete="SET NULL"),
        nullable=True,
    )
    converted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    metadata_: Mapped[dict | None] = mapped_column("metadata", JSONB, nullable=True)
