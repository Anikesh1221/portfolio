"""
Minimal in-memory rate limiter for the login endpoint.

How it works:
    For each client key (IP address + attempted username), we keep a
    rolling list of attempt timestamps. If the number of attempts within
    LOGIN_RATE_LIMIT_WINDOW_SECONDS exceeds LOGIN_RATE_LIMIT_ATTEMPTS,
    further attempts are rejected with 429 Too Many Requests until the
    window rolls forward. Successful logins also clear the counter for
    that key.

Why keyed on IP + username (not IP alone):
    Prevents a single legitimate user with a flaky client from locking
    out other usernames behind a shared IP (e.g. office NAT), while still
    stopping brute-force attempts against one account or from one source.

Production note:
    This in-memory store resets on process restart and does not share
    state across multiple backend instances. For a multi-instance
    production deployment, replace this with a shared store such as
    Redis (e.g. via `slowapi` + Redis, or a dedicated WAF/API gateway
    rate limit rule). The interface below is intentionally small so it
    can be swapped out without touching the router code.
"""
import time
from collections import defaultdict
from threading import Lock

from app.config import settings

_attempts: dict[str, list[float]] = defaultdict(list)
_lock = Lock()


def _key(ip: str, username: str) -> str:
    return f"{ip}:{username.lower()}"


def is_rate_limited(ip: str, username: str) -> bool:
    now = time.time()
    window_start = now - settings.LOGIN_RATE_LIMIT_WINDOW_SECONDS
    key = _key(ip, username)
    with _lock:
        attempts = [t for t in _attempts[key] if t >= window_start]
        _attempts[key] = attempts
        return len(attempts) >= settings.LOGIN_RATE_LIMIT_ATTEMPTS


def record_attempt(ip: str, username: str) -> None:
    key = _key(ip, username)
    with _lock:
        _attempts[key].append(time.time())


def clear_attempts(ip: str, username: str) -> None:
    key = _key(ip, username)
    with _lock:
        _attempts.pop(key, None)
