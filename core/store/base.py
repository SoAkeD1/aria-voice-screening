"""The store interface. Everything that saves or loads data goes through this.

Two implementations: `JsonStore` (local files, now) and a Postgres store (when Supabase is added).
Because callers only see this interface, switching is a setting (DATA_BACKEND), not a rewrite.
"""

from collections.abc import Iterator
from contextlib import AbstractContextManager
from datetime import datetime
from typing import Any, Protocol, TypeVar

from core.models import Job, Record

R = TypeVar("R", bound=Record)


class NotFound(LookupError):
    pass


class AlreadyExists(ValueError):
    pass


class Store(Protocol):
    def insert(self, record: R) -> R: ...

    def get(self, cls: type[R], record_id: str) -> R: ...

    def update(self, record: R) -> R: ...

    def delete(self, cls: type[R], record_id: str) -> None: ...

    def list(self, cls: type[R], **equals: Any) -> list[R]: ...

    def lock(self, key: str) -> AbstractContextManager[None]:
        """Hold an exclusive lock across processes, e.g. while changing one application."""
        ...

    def enqueue_job(
        self,
        kind: str,
        payload: dict[str, Any],
        idempotency_key: str | None = None,
        run_after: datetime | None = None,
    ) -> Job:
        """Queue a job. If a job with the same idempotency key exists, return that one instead."""
        ...

    def claim_next_job(self) -> Job | None:
        """Atomically take the oldest due job and mark it running. Never hands a job out twice."""
        ...


def iter_matching[T: Record](records: Iterator[T], equals: dict[str, Any]) -> list[T]:
    return [r for r in records if all(getattr(r, k) == v for k, v in equals.items())]
