"""Store that keeps each record as one JSON file: data/<collection>/<id>.json.

Rules that keep it safe enough for a demo:
- Atomic writes: write `<id>.json.tmp`, then rename over the real file. A crash never leaves half
  a file, because a rename either happens completely or not at all.
- Cross-process locks: a lock is a file created with O_EXCL, which the operating system creates
  for exactly one process. Used for claiming jobs and for status changes.
- Known limits: no indexes (listing reads every file), no multi-record transactions.
"""

import json
import os
import time
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from core.models import SCHEMA_VERSION, Job, JobStatus, Record, now
from core.store.base import AlreadyExists, NotFound, R, iter_matching
from core.store.migrations import migrate_record

LOCK_TIMEOUT_S = 10.0
STALE_LOCK_S = 30.0  # a lock older than this was left by a crashed process


class LockTimeout(TimeoutError):
    pass


# A running job not finished within this time is assumed abandoned and may be claimed again.
# Longer than any single job may take (LLM calls time out after 60 s, with a few retries).
JOB_LEASE = timedelta(minutes=5)


class JsonStore:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        (self.root / "_locks").mkdir(exist_ok=True)

    # ----------------------------------------------------------------- files

    def _path(self, cls: type[Record], record_id: str) -> Path:
        if not record_id or any(c in record_id for c in "/\\.:"):
            raise ValueError(f"invalid record id: {record_id!r}")
        return self.root / cls.collection / f"{record_id}.json"

    @staticmethod
    def _write_atomic(path: Path, data: dict[str, Any]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, path)

    def _load(self, cls: type[R], path: Path) -> R:
        data = json.loads(path.read_text(encoding="utf-8"))
        if data.get("schema_version", 1) < SCHEMA_VERSION:
            data = migrate_record(cls.collection, data)
        return cls.model_validate(data)

    # ----------------------------------------------------------------- CRUD

    def insert(self, record: R) -> R:
        path = self._path(type(record), record.id)
        if path.exists():
            raise AlreadyExists(f"{record.collection}/{record.id} already exists")
        self._write_atomic(path, record.model_dump(mode="json"))
        return record

    def get(self, cls: type[R], record_id: str) -> R:
        path = self._path(cls, record_id)
        if not path.exists():
            raise NotFound(f"{cls.collection}/{record_id} not found")
        return self._load(cls, path)

    def update(self, record: R) -> R:
        path = self._path(type(record), record.id)
        if not path.exists():
            raise NotFound(f"{record.collection}/{record.id} not found")
        record.updated_at = now()
        self._write_atomic(path, record.model_dump(mode="json"))
        return record

    def delete(self, cls: type[R], record_id: str) -> None:
        self._path(cls, record_id).unlink(missing_ok=True)

    def _iter(self, cls: type[R]) -> Iterator[R]:
        folder = self.root / cls.collection
        if folder.exists():
            for path in sorted(folder.glob("*.json")):
                yield self._load(cls, path)

    def list(self, cls: type[R], **equals: Any) -> list[R]:
        return iter_matching(self._iter(cls), equals)

    # ----------------------------------------------------------------- locks

    @contextmanager
    def lock(self, key: str):
        safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in key)
        path = self.root / "_locks" / f"{safe}.lock"
        deadline = time.monotonic() + LOCK_TIMEOUT_S
        while True:
            try:
                fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, str(os.getpid()).encode())
                os.close(fd)
                break
            except (FileExistsError, PermissionError):
                # Windows raises PermissionError while another process is deleting the file.
                try:
                    if time.time() - path.stat().st_mtime > STALE_LOCK_S:
                        path.unlink(missing_ok=True)
                        continue
                except FileNotFoundError:
                    continue
                except PermissionError:
                    pass  # being deleted right now; wait and try again
                if time.monotonic() > deadline:
                    raise LockTimeout(f"could not lock {key!r} within {LOCK_TIMEOUT_S}s") from None
                time.sleep(0.02)
        try:
            yield
        finally:
            path.unlink(missing_ok=True)

    # ----------------------------------------------------------------- jobs

    def enqueue_job(
        self,
        kind: str,
        payload: dict[str, Any],
        idempotency_key: str | None = None,
        run_after: datetime | None = None,
    ) -> Job:
        with self.lock("jobs"):
            if idempotency_key:
                existing = self.list(Job, idempotency_key=idempotency_key)
                if existing:
                    return existing[0]
            job = Job(kind=kind, payload=payload, idempotency_key=idempotency_key)
            if run_after:
                job.run_after = run_after
            return self.insert(job)

    def claim_next_job(self) -> Job | None:
        """Claim the earliest due job. A job left `running` longer than JOB_LEASE (its worker
        crashed or was stopped) counts as due again, so nothing stays stuck forever."""
        with self.lock("jobs"):
            stale_before = now() - JOB_LEASE
            due = [
                j
                for j in self._iter(Job)
                if (j.status == JobStatus.QUEUED and j.run_after <= now())
                or (j.status == JobStatus.RUNNING and j.updated_at < stale_before)
            ]
            if not due:
                return None
            job = min(due, key=lambda j: (j.run_after, j.created_at))
            job.status = JobStatus.RUNNING
            job.attempts += 1
            return self.update(job)
