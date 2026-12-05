import time
from collections import defaultdict, deque
from threading import Lock

from fastapi import HTTPException, Request

from app.core.config import settings


class RateLimiter:
    """
    Tiny in-process sliding-window limiter, used as a FastAPI dependency.

    Limits are per client IP and per limiter name. State lives in memory, so
    it is per-process: with several workers/instances use a shared store
    (e.g. Redis) instead. Behind a reverse proxy, run uvicorn with
    --proxy-headers so request.client.host is the real client address.
    """

    def __init__(self, name: str, max_calls: int, window_seconds: int):
        self.name = name
        self.max_calls = max_calls
        self.window_seconds = window_seconds
        self._hits: dict[str, deque] = defaultdict(deque)
        self._lock = Lock()

    def __call__(self, request: Request) -> None:
        if not settings.rate_limit_enabled:
            return

        client = request.client.host if request.client else "unknown"
        now = time.monotonic()

        with self._lock:
            hits = self._hits[client]

            while hits and hits[0] <= now - self.window_seconds:
                hits.popleft()

            if len(hits) >= self.max_calls:
                retry_after = int(self.window_seconds - (now - hits[0])) + 1
                raise HTTPException(
                    status_code=429,
                    detail="Too many attempts. Please try again later.",
                    headers={"Retry-After": str(retry_after)},
                )

            hits.append(now)

            # Drop idle clients so the dict cannot grow forever.
            if len(self._hits) > 10_000:
                for key in [k for k, v in self._hits.items() if not v]:
                    del self._hits[key]

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


login_limiter = RateLimiter("login", max_calls=10, window_seconds=300)
register_limiter = RateLimiter("register", max_calls=10, window_seconds=3600)
