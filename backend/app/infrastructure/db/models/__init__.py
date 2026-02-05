"""
PP ERP — SQLAlchemy ORM models (unified data layer).
Import all models here so Alembic and Base.metadata see them.
"""
from app.infrastructure.db.models.tenant import Tenant
from app.infrastructure.db.models.user import User
from app.infrastructure.db.models.role import Role
from app.infrastructure.db.models.user_role import UserRole
from app.infrastructure.db.models.role_permission import RolePermission
from app.infrastructure.db.models.party import Party, PartyRoleModel
from app.infrastructure.db.models.transaction import Transaction, TransactionLine
from app.infrastructure.db.models.product import Product, Warehouse, Stock, StockMovement
from app.infrastructure.db.models.workflow import WorkflowDefinition, WorkflowInstance
from app.infrastructure.db.models.workflow_history import WorkflowInstanceHistory
# Finance + CRM
from app.infrastructure.db.models.lead import Lead
from app.infrastructure.db.models.pipeline import Pipeline, PipelineStage
from app.infrastructure.db.models.deal import Deal
from app.infrastructure.db.models.activity import Activity
from app.infrastructure.db.models.payment_allocation import PaymentAllocation
from app.infrastructure.db.models.account import Account
from app.infrastructure.db.models.journal_line import JournalLine

__all__ = [
    "Tenant",
    "User",
    "Role",
    "UserRole",
    "RolePermission",
    "Party",
    "PartyRoleModel",
    "Transaction",
    "TransactionLine",
    "Product",
    "Warehouse",
    "Stock",
    "StockMovement",
    "WorkflowDefinition",
    "WorkflowInstance",
    "WorkflowInstanceHistory",
    "Lead",
    "Pipeline",
    "PipelineStage",
    "Deal",
    "Activity",
    "PaymentAllocation",
    "Account",
    "JournalLine",
]
