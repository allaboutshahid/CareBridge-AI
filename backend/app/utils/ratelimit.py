import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request

_hits: dict = defaultdict(deque)


def rate_limit(max_calls: int = 10, window_seconds: int = 60):
    """Simple in-memory sliding-window limiter per client IP and path (single-server use)."""
    def dependency(request: Request):
        key = (request.client.host if request.client else "unknown", request.url.path)
        now = time.monotonic()
        q = _hits[key]
        while q and now - q[0] > window_seconds:
            q.popleft()
        if len(q) >= max_calls:
            raise HTTPException(429, "Too many requests. Please try again later.")
        q.append(now)
    return dependency


def reset_limits() -> None:
    _hits.clear()
