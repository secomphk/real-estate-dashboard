"""요청/응답 로깅 미들웨어."""
from __future__ import annotations

import logging
import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

logger = logging.getLogger("api.access")


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        req_id = str(uuid.uuid4())[:8]
        start = time.monotonic()

        logger.info(
            "[%s] → %s %s  client=%s",
            req_id, request.method, request.url.path,
            request.client.host if request.client else "-",
        )

        response = await call_next(request)
        elapsed_ms = (time.monotonic() - start) * 1000

        logger.info(
            "[%s] ← %d  %.1fms",
            req_id, response.status_code, elapsed_ms,
        )
        response.headers["X-Request-Id"] = req_id
        response.headers["X-Response-Time"] = f"{elapsed_ms:.1f}ms"
        return response
