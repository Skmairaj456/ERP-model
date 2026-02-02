"""Party and PartyRole — unified actor (customer, vendor, employee)."""
from uuid import uuid4

from sqlalchemy import String, ForeignKey, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.domain.shared.enums import PartyType, PartyRole
from app.infrastructure.db.base import Base, TenantMixin, AuditMixin


class Party(Base, TenantMixin, AuditMixin):
    __tablename__ = "party"

    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    type: Mapped[str] = mapped_column(
        SQLEnum(PartyType),
        nullable=False,
        default=PartyType.ORGANIZATION.value,
    )
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    legal_name: Mapped[str | None] = mapped_column(String(256), nullable=True)
    email: Mapped[str | None] = mapped_column(String(256), nullable=True, index=True)
    phone: Mapped[str | None] = mapped_column(String(64), nullable=True)
    address: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    gstin: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)
    pan: Mapped[str | None] = mapped_column(String(16), nullable=True)
    tax_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    metadata_: Mapped[dict | None] = mapped_column("metadata", JSONB, nullable=True)

    roles: Mapped[list["PartyRoleModel"]] = relationship(
        "PartyRoleModel",
        back_populates="party",
        lazy="selectin",
    )


class PartyRoleModel(Base, TenantMixin):
    __tablename__ = "party_role"

    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    party_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("party.id", ondelete="CASCADE"),
        nullable=False,
    )
    role: Mapped[str] = mapped_column(
        SQLEnum(PartyRole),
        nullable=False,
    )
    effective_from: Mapped[str | None] = mapped_column(String(32), nullable=True)
    effective_to: Mapped[str | None] = mapped_column(String(32), nullable=True)
    metadata_: Mapped[dict | None] = mapped_column("metadata", JSONB, nullable=True)

    party: Mapped["Party"] = relationship("Party", back_populates="roles")
