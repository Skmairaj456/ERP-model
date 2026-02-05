"""
PP ERP — Request ID and structured request logging.
Sets X-Request-ID on request/response; logs one structured line per request.
"""
import logging
import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from app.config import get_settings

LOG = logging.getLogger("app.request")


class RequestIdLoggingMiddleware(BaseHTTPMiddleware):
    """
    Generate or propagate X-Request-ID; attach to request.state and response.
    After each request, log one structured line: method, path, status, duration_ms, request_id.
    """

    skip_paths = ("/health", "/docs", "/redoc", "/openapi.json")

    async def dispatch(self, request: Request, call_next):
        settings = get_settings()
        header_name = settings.request_id_header
        request_id = request.headers.get(header_name) or str(uuid.uuid4())
        request.state.request_id = request_id

        start = time.perf_counter()
        response = await call_next(request)
        duration_ms = round((time.perf_counter() - start) * 1000, 2)

        response.headers[header_name] = request_id

        if request.url.path not in self.skip_paths:
            LOG.info(
                "request_id=%s method=%s path=%s status=%s duration_ms=%s",
                request_id,
                request.method,
                request.url.path,
                response.status_code,
                duration_ms,
                extra={
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": response.status_code,
                    "duration_ms": duration_ms,
                },
            )

        return response
