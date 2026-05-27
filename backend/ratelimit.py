"""Per-IP rate limiting for the generate endpoint.

Counts are kept in memory, so they reset on restart and aren't shared between
workers. That's fine for a single-process deployment; a scaled setup would need a
shared store. Behind a proxy, start uvicorn with --proxy-headers, otherwise
every request looks like it comes from the proxy.
"""

import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request

from config import settings

_hits: dict[str, deque] = defaultdict(deque)
_WINDOW_SECONDS = 60.0


def rate_limit(request: Request) -> None:
    """Reject with 429 if the client IP exceeds the per-minute budget."""
    limit = settings.RATE_LIMIT_PER_MINUTE
    if limit <= 0:
        return

    ip = request.client.host if request.client else "unknown"
    now = time.monotonic()
    hits = _hits[ip]
    while hits and now - hits[0] > _WINDOW_SECONDS:
        hits.popleft()

    if len(hits) >= limit:
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded. Please wait a moment and try again.",
        )
    hits.append(now)
