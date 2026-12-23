import time
from collections import defaultdict, deque

from fastapi import Request

from app.core.exceptions import AppError


def rate_limit(limit: int, seconds: int = 60):
    hits = defaultdict(deque)

    async def check(request: Request) -> None:
        ip = request.client.host if request.client else "unknown"
        now = time.monotonic()
        record = hits[ip]
        while record and record[0] + seconds <= now:
            record.popleft()
        if len(record) >= limit:
            raise AppError(429, "TOO_MANY_REQUESTS", "요청이 너무 많습니다. 잠시 후 다시 시도해 주세요.")
        record.append(now)

    return check
