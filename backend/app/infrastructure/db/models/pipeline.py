"""Pipeline and PipelineStage — CRM deal stages."""
from uuid import uuid4

from sqlalchemy import String, ForeignKey, Integer, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.db.base import Base, TenantMixin, TimestampMixin


class Pipeline(Base, TenantMixin, TimestampMixin):
    __tablename__ = "pipeline"

    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    is_default: Mapped[bool] = mapped_column(nullable=False, default=False)

    stages: Mapped[list["PipelineStage"]] = relationship(
        "PipelineStage",
        back_populates="pipeline",
        lazy="selectin",
        order_by="PipelineStage.sequence",
    )


class PipelineStage(Base, TenantMixin):
    __tablename__ = "pipeline_stage"

    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    pipeline_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("pipeline.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    sequence: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_won: Mapped[bool] = mapped_column(nullable=False, default=False)
    is_lost: Mapped[bool] = mapped_column(nullable=False, default=False)

    pipeline: Mapped["Pipeline"] = relationship("Pipeline", back_populates="stages")
