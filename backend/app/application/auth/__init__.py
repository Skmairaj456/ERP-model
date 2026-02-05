"""Auth application: load current user with roles and permissions."""

from app.application.auth.service import (
    assign_user_to_role,
    ensure_default_member_role,
    get_user_role_names,
    load_current_user,
)

__all__ = [
    "assign_user_to_role",
    "ensure_default_member_role",
    "get_user_role_names",
    "load_current_user",
]
