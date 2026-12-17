"""Small in-memory sliding-window limiter. Per process, so it suits a single instance;
use Redis if you ever run several."""
import threading
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request

_hits: dict[str, deque] = defaultdict(deque)
_lock = threading.Lock()


def check(key: str, limit: int, window: int, message: str = "Too many attempts. Please wait a few minutes and try again.") -> None:
    now = time.monotonic()
    with _lock:
        if len(_hits) > 5000:  # drop idle keys
            for k in [k for k, q in _hits.items() if not q or now - q[-1] > window]:
                del _hits[k]
        q = _hits[key]
        while q and now - q[0] > window:
            q.popleft()
        if len(q) >= limit:
            retry = int(window - (now - q[0])) + 1
            raise HTTPException(429, message, headers={"Retry-After": str(retry)})
        q.append(now)


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def reset() -> None:
    _hits.clear()
