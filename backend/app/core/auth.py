"""
PP ERP — Password hashing and JWT helpers.
Uses bcrypt directly for passwords (avoids passlib/bcrypt version conflicts); python-jose for JWT.
Bcrypt limits password to 72 bytes; we truncate to avoid ValueError.
"""
from datetime import datetime, timedelta, timezone
from uuid import UUID

import bcrypt
from jose import JWTError, jwt

from app.config import get_settings

BCRYPT_ROUNDS = 12
BCRYPT_MAX_PASSWORD_BYTES = 72


def _password_bytes(plain: str) -> bytes:
    """Encode password to bytes, truncate to bcrypt's 72-byte limit."""
    raw = plain.encode("utf-8")
    return raw[:BCRYPT_MAX_PASSWORD_BYTES] if len(raw) > BCRYPT_MAX_PASSWORD_BYTES else raw


def hash_password(plain: str) -> str:
    """Hash a plain password for storage."""
    secret = _password_bytes(plain)
    hashed = bcrypt.hashpw(secret, bcrypt.gensalt(rounds=BCRYPT_ROUNDS))
    return hashed.decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    """Verify plain password against stored hash."""
    secret = _password_bytes(plain)
    try:
        return bcrypt.checkpw(secret, hashed.encode("utf-8"))
    except Exception:
        return False


def create_access_token(
    sub: str,
    *,
    tenant_slug: str | None = None,
    tenant_id: str | None = None,
    email: str | None = None,
    roles: list[str] | None = None,
) -> str:
    """Create JWT with sub (user id), tenant, email, and roles for RBAC."""
    settings = get_settings()
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=settings.access_token_expire_minutes
    )
    payload = {
        "sub": str(sub),
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "type": "access",
    }
    if tenant_slug is not None:
        payload["tenant_slug"] = tenant_slug
    if tenant_id is not None:
        payload["tenant_id"] = str(tenant_id)
    if email is not None:
        payload["email"] = email
    if roles is not None:
        payload["roles"] = roles
    return jwt.encode(
        payload,
        settings.secret_key,
        algorithm=settings.algorithm,
    )


def decode_access_token(token: str) -> dict | None:
    """
    Decode and validate JWT. Returns payload dict or None if invalid/expired.
    """
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm],
        )
        if payload.get("type") != "access":
            return None
        return payload
    except JWTError:
        return None


def get_sub_as_uuid(payload: dict) -> UUID | None:
    """Extract sub claim as UUID or None."""
    sub = payload.get("sub")
    if not sub:
        return None
    try:
        return UUID(str(sub))
    except (ValueError, TypeError):
        return None
