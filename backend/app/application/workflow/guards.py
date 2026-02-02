"""
PP ERP — Workflow guard evaluation.
Guards determine whether a transition is allowed (role, amount, expression).
"""
from typing import Any


def _get_nested(data: dict, path: str) -> Any:
    """Get value at path 'a.b.c' from dict. Returns None if missing."""
    for key in path.split("."):
        data = data.get(key) if isinstance(data, dict) else None
        if data is None:
            return None
    return data


def _parse_simple_expr(expr: str) -> tuple[str, str, Any] | None:
    """
    Parse simple comparison: 'entity.total_amount >= 0' or 'context.role == "admin"'.
    Returns (left_path, op, right_value) or None if not parseable.
    Right value is int, float, or string (strip quotes).
    """
    expr = expr.strip()
    for op in (">=", "<=", "!=", "==", ">", "<"):
        if op in expr:
            parts = expr.split(op, 1)
            if len(parts) != 2:
                return None
            left = parts[0].strip()
            right = parts[1].strip()
            if not (left.startswith("entity.") or left.startswith("context.")):
                return None
            # Parse right side
            if right.startswith('"') and right.endswith('"'):
                value = right[1:-1].replace('\\"', '"')
            elif right.startswith("'") and right.endswith("'"):
                value = right[1:-1].replace("\\'", "'")
            elif right.lower() == "true":
                value = True
            elif right.lower() == "false":
                value = False
            elif "." in right and right.replace(".", "").replace("-", "").isdigit():
                try:
                    value = float(right)
                except ValueError:
                    value = right
            elif right.isdigit() or (right.startswith("-") and right[1:].isdigit()):
                value = int(right)
            else:
                try:
                    value = float(right)
                except ValueError:
                    value = right
            return (left, op, value)
    return None


def _compare(value: Any, op: str, target: Any) -> bool:
    """Safe comparison. Handles type coercion for numbers."""
    try:
        if op == "==":
            return value == target
        if op == "!=":
            return value != target
        # Numeric comparison
        v = float(value) if value is not None and value != "" else 0
        t = float(target) if target is not None and target != "" else 0
        if op == ">=":
            return v >= t
        if op == "<=":
            return v <= t
        if op == ">":
            return v > t
        if op == "<":
            return v < t
    except (TypeError, ValueError):
        return False
    return False


def evaluate_guard(
    guard_def: dict[str, Any],
    *,
    context: dict[str, Any],
    entity: dict[str, Any],
    actor_roles: list[str] | None = None,
) -> bool:
    """
    Evaluate a single guard definition.
    Returns True if the transition is allowed.

    Guard types:
    - always: always True
    - role: actor_roles must intersect guard["roles"]
    - min_amount: entity[field] >= min (numeric)
    - expression: simple comparison expr (entity.xxx op value / context.xxx op value)
    """
    guard_type = guard_def.get("type", "always")
    actor_roles = actor_roles or []

    if guard_type == "always" or guard_type is None:
        return True

    if guard_type == "role":
        roles = guard_def.get("roles") or []
        return bool(set(actor_roles) & set(roles))

    if guard_type == "min_amount":
        field = guard_def.get("field", "total_amount")
        min_val = guard_def.get("min", 0)
        raw = _get_nested(entity, field)
        try:
            val = float(raw) if raw is not None else 0
        except (TypeError, ValueError):
            val = 0
        return val >= min_val

    if guard_type == "expression":
        expr = guard_def.get("expr", "")
        parsed = _parse_simple_expr(expr)
        if not parsed:
            return False
        left_path, op, right_val = parsed
        if left_path.startswith("entity."):
            val = _get_nested(entity, left_path.replace("entity.", "", 1))
        else:
            val = _get_nested(context, left_path.replace("context.", "", 1))
        return _compare(val, op, right_val)

    return False
