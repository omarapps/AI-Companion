from __future__ import annotations

import uuid
import time

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware

from backend.utils.logger import get_logger

logger = get_logger(__name__)


class LoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request_id = str(uuid.uuid4())[:8]
        request.state.request_id = request_id
        start = time.time()

        logger.info("request_started", request_id=request_id, method=request.method, path=request.url.path)

        try:
            response = await call_next(request)
            elapsed = time.time() - start
            logger.info(
                "request_completed",
                request_id=request_id,
                status_code=response.status_code,
                duration_ms=round(elapsed * 1000),
            )
            response.headers["X-Request-ID"] = request_id
            return response
        except Exception as e:
            elapsed = time.time() - start
            logger.error(
                "request_failed",
                request_id=request_id,
                error=str(e),
                duration_ms=round(elapsed * 1000),
            )
            raise
