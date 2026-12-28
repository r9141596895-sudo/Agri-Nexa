"""
Lightweight sliding-window IP rate limiter for sensitive API endpoints.
Respects proxy headers (X-Forwarded-For) on Vercel and skips cleanly when disabled in tests.
"""

from collections import defaultdict, deque
import time
from threading import Lock
from fastapi import HTTPException, Request

from backend.app.core.config import settings


class SlidingWindowRateLimiter:
    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def check(self, key: str, max_requests: int, window_seconds: int = 60) -> None:
        if not settings.RATE_LIMIT_ENABLED:
            return
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            bucket = self._hits[key]
            while bucket and bucket[0] < cutoff:
                bucket.popleft()
            if len(bucket) >= max_requests:
                retry_after = max(1, int(bucket[0] + window_seconds - now) + 1)
                raise HTTPException(
                    status_code=429,
                    detail="Rate limit exceeded. Please wait briefly before trying again.",
                    headers={"Retry-After": str(retry_after)},
                )
            bucket.append(now)


rate_limiter = SlidingWindowRateLimiter()


def client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


def rate_limit_auth(request: Request) -> None:
    rate_limiter.check(f"auth:{client_ip(request)}", max_requests=40, window_seconds=60)


def rate_limit_ai(request: Request) -> None:
    rate_limiter.check(f"ai:{client_ip(request)}", max_requests=60, window_seconds=60)


def rate_limit_public(request: Request) -> None:
    rate_limiter.check(f"public:{client_ip(request)}", max_requests=120, window_seconds=60)
