"""
Simple in-memory token-bucket rate limiter middleware (per-IP).
"""

from __future__ import annotations

import threading
import time
from typing import Dict, Tuple

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from config import settings
from logger import get_logger

logger = get_logger(__name__)


class TokenBucket:
    """Per-key token bucket. Refill rate = capacity tokens per `period_seconds`."""

    def __init__(self, capacity: int, period_seconds: float = 60.0):
        self.capacity = max(1, capacity)
        self.period = period_seconds
        self.refill_rate = self.capacity / self.period  # tokens/sec
        self._buckets: Dict[str, Tuple[float, float]] = {}
        self._lock = threading.Lock()

    def allow(self, key: str) -> Tuple[bool, float]:
        """
        Try to consume one token for `key`. Returns (allowed, retry_after_seconds).
        """
        now = time.monotonic()
        with self._lock:
            tokens, last = self._buckets.get(key, (float(self.capacity), now))
            elapsed = now - last
            tokens = min(self.capacity, tokens + elapsed * self.refill_rate)
            if tokens >= 1.0:
                tokens -= 1.0
                self._buckets[key] = (tokens, now)
                return True, 0.0
            # Not enough; compute retry-after
            needed = 1.0 - tokens
            retry_after = needed / self.refill_rate
            self._buckets[key] = (tokens, now)
            return False, retry_after


# Paths that should not be rate-limited
EXEMPT_PATHS = {"/health", "/", "/favicon.ico"}


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Per-IP rate limiter middleware."""

    def __init__(self, app, capacity: int | None = None):
        super().__init__(app)
        cap = capacity if capacity is not None else settings.RATE_LIMIT_PER_MINUTE
        self.bucket = TokenBucket(capacity=cap, period_seconds=60.0)

    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        if path in EXEMPT_PATHS or path.startswith("/static"):
            return await call_next(request)

        client = request.client
        ip = client.host if client else "unknown"
        allowed, retry_after = self.bucket.allow(ip)
        if not allowed:
            logger.warning(
                "rate limit exceeded",
                extra={"event": "rate_limit", "ip": ip, "path": path},
            )
            return JSONResponse(
                status_code=429,
                content={
                    "success": False,
                    "error": {
                        "code": "rate_limit_exceeded",
                        "message": "Too many requests. Please slow down.",
                        "retry_after": round(retry_after, 2),
                    },
                },
                headers={"Retry-After": str(max(1, int(retry_after) + 1))},
            )
        return await call_next(request)
