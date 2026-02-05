"""
RBAC guards: has_permission and require_permission.
Use in REST (Depends) and GraphQL (resolve-time check).
"""

from fastapi import HTTPException

from app.domain.auth.models import CurrentUser


def has_permission(current_user: CurrentUser | None, permission: str) -> bool:
    """Return True if current_user has the given permission."""
    if current_user is None:
        return False
    return current_user.has_permission(permission)


def require_permission(
    current_user: CurrentUser | None,
    permission: str,
) -> None:
    """
    Raise 403 if current_user does not have the permission.
    Call from resolvers/endpoints after resolving current_user.
    """
    if current_user is None:
        raise HTTPException(
            status_code=401,
            detail="Not authenticated.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not current_user.has_permission(permission):
        raise HTTPException(
            status_code=403,
            detail=f"Permission required: {permission}",
        )
