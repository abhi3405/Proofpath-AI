"""Small in-process sliding-window limiter (use Redis-backed limiter when scaling beyond one instance)."""
import time, collections
from fastapi import HTTPException, Request

_hits: dict[str, collections.deque] = collections.defaultdict(collections.deque)

def limit(name: str, max_calls: int, per_seconds: int):
    def dep(request: Request):
        key = f"{name}:{request.client.host if request.client else 'x'}"
        now = time.time(); q = _hits[key]
        while q and q[0] < now - per_seconds: q.popleft()
        if len(q) >= max_calls:
            raise HTTPException(429, "Too many requests. Please slow down and try again shortly.")
        q.append(now)
    return dep
