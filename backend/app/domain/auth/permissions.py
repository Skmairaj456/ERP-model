"""
Permission names for RBAC. Simple strings; used in role_permission and has_permission.
Workflow-ready: sales.approve, finance.mark_paid etc. can gate transitions later.
"""


class Permission:
    """Permission name constants. Use string values in DB and checks."""

    # Workflow
    WORKFLOW_START = "workflow.start"
    WORKFLOW_FIRE = "workflow.fire"
    SALES_APPROVE = "sales.approve"
    FINANCE_MARK_PAID = "finance.mark_paid"

    # Tenants / org
    TENANT_VIEW = "tenant.view"
    TENANT_MANAGE = "tenant.manage"

    # Parties, transactions, products (view/edit)
    PARTY_VIEW = "party.view"
    PARTY_EDIT = "party.edit"
    TRANSACTION_VIEW = "transaction.view"
    TRANSACTION_EDIT = "transaction.edit"
    PRODUCT_VIEW = "product.view"
    PRODUCT_EDIT = "product.edit"

    @classmethod
    def all_values(cls) -> set[str]:
        """All permission string values for validation."""
        return {
            getattr(cls, k)
            for k in dir(cls)
            if not k.startswith("_") and isinstance(getattr(cls, k), str)
        }
