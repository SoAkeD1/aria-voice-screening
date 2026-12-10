"""Abuse limits for the public routes: per-address rate limits and the daily call budget.

The rate limiter keeps counts in memory, which is right for the single API process Aria runs.
With several API processes each would count separately; a shared store (Redis) would then be
needed. That is noted in the README.
"""

import threading
import time
from collections import defaultdict, deque
from datetime import UTC, datetime

from fastapi import HTTPException, Request

from core.config import Settings
from core.models import Call
from core.store.base import Store


class RateLimiter:
    def __init__(self, per_hour: int, window_s: float = 3600.0):
        self.per_hour = per_hour
        self.window_s = window_s
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str, now: float | None = None) -> None:
        """Count one request for `key`; raise 429 if the limit for the window is used up."""
        if self.per_hour <= 0:
            return
        t = time.monotonic() if now is None else now
        with self._lock:
            hits = self._hits[key]
            while hits and hits[0] <= t - self.window_s:
                hits.popleft()
            if len(hits) >= self.per_hour:
                wait_min = max(1, int((hits[0] + self.window_s - t) // 60) + 1)
                raise HTTPException(
                    429,
                    detail={"message": f"Too many attempts. Please try again in {wait_min} min."},
                )
            hits.append(t)

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


def client_address(request: Request, settings: Settings) -> str:
    if settings.trust_forwarded_for:
        # The last entry is the one our own proxy added (the address that connected to it).
        # Earlier entries come from the client and can be made up, so they are never used.
        forwarded = request.headers.get("x-forwarded-for", "")
        if forwarded.strip():
            return forwarded.split(",")[-1].strip()
    return request.client.host if request.client else "unknown"


def calls_today(store: Store, today: datetime | None = None) -> int:
    """Voice calls started today (UTC). Text test calls cost nothing and are not counted."""
    day = (today or datetime.now(UTC)).date()
    return sum(
        1
        for c in store.list(Call)
        if c.channel != "text" and c.created_at.astimezone(UTC).date() == day
    )


def check_daily_budget(store: Store, settings: Settings) -> None:
    if calls_today(store) >= settings.daily_call_limit:
        raise HTTPException(
            503,
            detail={
                "message": "Screening calls are paused for today. Please use the same link "
                "tomorrow; it stays valid for 7 days."
            },
        )
