"""add_role_user_role_role_permission

Revision ID: 6c786aea4388
Revises: c261f2827912
Create Date: 2026-02-04 12:03:31.726509

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "6c786aea4388"
down_revision: Union[str, None] = "c261f2827912"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "role",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("tenant_id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "name", name="uq_role_tenant_name"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenant.id"], ondelete="CASCADE"),
    )
    op.create_index(op.f("ix_role_name"), "role", ["name"], unique=False)
    op.create_index(op.f("ix_role_tenant_id"), "role", ["tenant_id"], unique=False)

    op.create_table(
        "user_role",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("role_id", sa.UUID(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "role_id", name="uq_user_role_user_role"),
        sa.ForeignKeyConstraint(["user_id"], ["app_user.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["role_id"], ["role.id"], ondelete="CASCADE"),
    )
    op.create_index(op.f("ix_user_role_user_id"), "user_role", ["user_id"], unique=False)
    op.create_index(op.f("ix_user_role_role_id"), "user_role", ["role_id"], unique=False)

    op.create_table(
        "role_permission",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("role_id", sa.UUID(), nullable=False),
        sa.Column("permission", sa.String(length=128), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("role_id", "permission", name="uq_role_permission_role_perm"),
        sa.ForeignKeyConstraint(["role_id"], ["role.id"], ondelete="CASCADE"),
    )
    op.create_index(op.f("ix_role_permission_role_id"), "role_permission", ["role_id"], unique=False)
    op.create_index(op.f("ix_role_permission_permission"), "role_permission", ["permission"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_role_permission_permission"), table_name="role_permission")
    op.drop_index(op.f("ix_role_permission_role_id"), table_name="role_permission")
    op.drop_table("role_permission")
    op.drop_index(op.f("ix_user_role_role_id"), table_name="user_role")
    op.drop_index(op.f("ix_user_role_user_id"), table_name="user_role")
    op.drop_table("user_role")
    op.drop_index(op.f("ix_role_tenant_id"), table_name="role")
    op.drop_index(op.f("ix_role_name"), table_name="role")
    op.drop_table("role")
