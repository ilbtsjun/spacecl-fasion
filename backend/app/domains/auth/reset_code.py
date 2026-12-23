import secrets
import time
from dataclasses import dataclass
from threading import Lock

CODE_SECONDS = 600
MAX_TRIES = 5


@dataclass
class ResetCode:
    code: str
    expires_at: float
    tries: int = 0


# shortcut: 서버 메모리에 둔다. 서버를 여러 대로 늘리면 Redis로 바꾼다.
_codes: dict[str, ResetCode] = {}
_lock = Lock()


def issue_code(email: str) -> str:
    code = f"{secrets.randbelow(1_000_000):06d}"
    _codes[email] = ResetCode(code=code, expires_at=time.monotonic() + CODE_SECONDS)
    return code


def check_code(email: str, code: str) -> bool:
    with _lock:
        saved = _codes.get(email)
        if saved is None:
            return False
        if saved.expires_at <= time.monotonic():
            _codes.pop(email)
            return False
        if not secrets.compare_digest(code, saved.code):
            saved.tries += 1
            if saved.tries == MAX_TRIES:
                _codes.pop(email)
            return False
        _codes.pop(email)
        return True
