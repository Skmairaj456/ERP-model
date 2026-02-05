"""
PP ERP — In-memory rate limiting by client IP.
Sliding-window style: N requests per minute; 429 when exceeded.
"""
import logging
import time
from collections import defaultdict
from typing import Dict, List

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from app.config import get_settings

LOG = logging.getLogger("app.ratelimit")

# In-memory: (ip -> list of request timestamps in current window)
_store: Dict[str, List[float]] = defaultdict(list)
_WINDOW_SEC = 60.0


def _clean_old(ts_list: List[float], window_sec: float = _WINDOW_SEC) -> None:
    now = time.monotonic()
    cutoff = now - window_sec
    while ts_list and ts_list[0] < cutoff:
        ts_list.pop(0)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Limit requests per client IP per minute. Disabled when rate_limit_per_minute is 0.
    Skips health, docs, and static paths.
    """

    skip_paths = ("/", "/health", "/docs", "/redoc", "/openapi.json", "/api/v1/db-status")

    async def dispatch(self, request: Request, call_next):
        settings = get_settings()
        limit = settings.rate_limit_per_minute
        if limit <= 0:
            return await call_next(request)

        path = request.url.path
        if path == "/" or any(path.startswith(p) for p in self.skip_paths if p != "/"):
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"
        key = client_ip

        now = time.monotonic()
        _clean_old(_store[key])
        if len(_store[key]) >= limit:
            LOG.warning("rate_limit_exceeded ip=%s path=%s limit=%s", client_ip, path, limit)
            return JSONResponse(
                status_code=429,
                content={"detail": "Too many requests. Try again later."},
                headers={"Retry-After": "60"},
            )

        _store[key].append(now)
        return await call_next(request)
