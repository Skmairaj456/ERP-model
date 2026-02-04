"""
PP ERP — Check database connection.
Run from backend folder:  py scripts/check_db.py   (or  python scripts/check_db.py)
Uses .env DATABASE_URL; reports success or the exact error (e.g. DNS, auth).
"""
import asyncio
import re
import socket
import ssl
import sys
from pathlib import Path
from urllib.parse import urlparse

# Ensure backend is on path and .env is loaded from backend dir
_backend_dir = Path(__file__).resolve().parent.parent
if str(_backend_dir) not in sys.path:
    sys.path.insert(0, str(_backend_dir))
import os
os.chdir(_backend_dir)


def get_dsn_and_ssl():
    """Load DATABASE_URL and DATABASE_SSL from .env (same as app)."""
    try:
        from app.config import get_settings
        settings = get_settings()
        url = settings.database_url
        ssl = getattr(settings, "database_ssl", False)
    except Exception as e:
        print(f"Failed to load config: {e}")
        print("Make sure you run from the backend folder:  python scripts/check_db.py")
        sys.exit(1)
    # asyncpg wants postgresql:// (no +asyncpg)
    if url.startswith("postgresql+asyncpg://"):
        url = url.replace("postgresql+asyncpg://", "postgresql://", 1)
    # Supabase (direct + pooler) requires SSL
    if "supabase" in url and not ssl:
        ssl = True
    return url, ssl


def check_dns(host: str, port: int = 5432) -> str | None:
    """Try to resolve host. Returns None if OK, else error message."""
    try:
        socket.getaddrinfo(host, port)
        return None
    except socket.gaierror as e:
        return f"DNS resolution failed: {e}"
    except Exception as e:
        return str(e)


async def check_connection():
    dsn, use_ssl = get_dsn_and_ssl()
    parsed = urlparse(dsn)
    host = parsed.hostname or "localhost"
    port = parsed.port or 5432
    # Mask password in output
    safe_dsn = re.sub(r":([^:@]+)@", ":****@", dsn)

    print("PP ERP — DB connection check")
    print("-" * 50)
    print(f"Host: {host}:{port}")
    print(f"DSN:  {safe_dsn}")
    print(f"SSL:  {use_ssl}")
    print()

    # 1. DNS
    err = check_dns(host, port)
    if err:
        print(f"FAIL — {err}")
        print("Fix: check internet, DNS (e.g. 8.8.8.8), or try Supabase pooler URI.")
        sys.exit(1)
    print("OK — DNS resolution succeeded")

    # 2. Connect and query
    try:
        import asyncpg
    except ImportError:
        print("FAIL — asyncpg not installed. Run: pip install asyncpg")
        sys.exit(1)

    # Supabase pooler uses a cert chain that fails default verify; use CERT_NONE
    ssl_ctx = None
    if use_ssl:
        ssl_ctx = ssl.create_default_context()
        ssl_ctx.check_hostname = False
        ssl_ctx.verify_mode = ssl.CERT_NONE

    try:
        conn = await asyncpg.connect(dsn, ssl=ssl_ctx)
        try:
            row = await conn.fetchrow(
                "SELECT 1 AS ok, current_database() AS db, current_user AS usr"
            )
            print(f"OK — Connected to database: {row['db']} (user: {row['usr']})")
            # Optional: PostgreSQL version
            ver = await conn.fetchval("SELECT version()")
            print(f"     {ver}")
        finally:
            await conn.close()
    except Exception as e:
        print(f"FAIL — Connection error: {e}")
        sys.exit(1)

    print("-" * 50)
    print("DB connection check passed.")


if __name__ == "__main__":
    asyncio.run(check_connection())
