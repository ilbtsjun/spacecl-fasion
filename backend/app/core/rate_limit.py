import time
from collections import defaultdict, deque
from threading import Lock

from fastapi import Request

from app.core.deps import CurrentUser
from app.core.exceptions import AppError


MAX_KEYS = 10_000


def limiter(limit: int, seconds: int):
    hits = defaultdict(deque)
    lock = Lock()

    def hit(key: str | int) -> None:
        now = time.monotonic()
        with lock:
            if len(hits) > MAX_KEYS:
                for old in [k for k, r in hits.items() if not r or r[-1] + seconds <= now]:
                    del hits[old]
            record = hits[key]
            while record and record[0] + seconds <= now:
                record.popleft()
            if len(record) >= limit:
                raise AppError(
                    429, "TOO_MANY_REQUESTS", "요청이 너무 많습니다. 잠시 후 다시 시도해 주세요."
                )
            record.append(now)

    return hit


def rate_limit(limit: int, seconds: int = 60):
    hit = limiter(limit, seconds)

    async def check(request: Request) -> None:
        hit(request.client.host if request.client else "unknown")

    return check


def user_rate_limit(limit: int, seconds: int = 60):
    hit = limiter(limit, seconds)

    async def check(user: CurrentUser) -> None:
        hit(user.id)

    return check
