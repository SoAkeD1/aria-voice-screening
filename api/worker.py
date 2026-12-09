"""Background job worker: one process that runs queued jobs from the store.

Run:  uv run python -m api.worker      (started by `npm run dev`)

- Jobs are claimed atomically, so two workers never run the same job.
- A failed job is retried with a growing delay (30 s, 60 s, ...) up to its max attempts.
- After the last attempt the application is marked `failed` with a reason, never left stuck.
"""

import logging
import signal
import time
from collections.abc import Callable
from datetime import timedelta

from core.applications import PREPARE_JOB, prepare_plan
from core.config import get_settings
from core.llm import LLM, get_llm
from core.models import Actor, Application, ApplicationStatus, Job, JobStatus, now
from core.status import can_transition, transition
from core.store import Store, get_store

log = logging.getLogger("aria.worker")
POLL_SECONDS = 1.0
RETRY_BASE_SECONDS = 30


def handle_prepare(store: Store, job: Job, llm: LLM) -> None:
    prepare_plan(store, job.payload["application_id"], llm, get_settings().llm_prep_model)


HANDLERS: dict[str, Callable[[Store, Job, LLM], None]] = {PREPARE_JOB: handle_prepare}


def _give_up(store: Store, job: Job, error: str) -> None:
    app_id = job.payload.get("application_id")
    if not app_id:
        return
    app = store.get(Application, app_id)
    if can_transition(app.status, ApplicationStatus.FAILED, Actor.SYSTEM):
        transition(
            store, app_id, ApplicationStatus.FAILED, actor=Actor.SYSTEM, actor_name="job-worker",
            reason=f"{job.kind} failed after {job.attempts} attempts: {error[:200]}",
        )  # fmt: skip


def run_once(store: Store, llm: LLM) -> bool:
    """Run one due job. Returns False when there was nothing to do."""
    job = store.claim_next_job()
    if job is None:
        return False
    handler = HANDLERS.get(job.kind)
    try:
        if handler is None:
            raise RuntimeError(f"no handler for job kind {job.kind!r}")
        handler(store, job, llm)
        job.status, job.last_error = JobStatus.DONE, None
        log.info("job %s %s done", job.kind, job.id)
    except Exception as exc:
        job.last_error = f"{type(exc).__name__}: {exc}"[:500]
        if job.attempts < job.max_attempts:
            job.status = JobStatus.QUEUED
            job.run_after = now() + timedelta(seconds=RETRY_BASE_SECONDS * 2 ** (job.attempts - 1))
            log.warning(
                "job %s %s failed (attempt %d), will retry: %s",
                job.kind,
                job.id,
                job.attempts,
                job.last_error,
            )
        else:
            job.status = JobStatus.FAILED
            log.error("job %s %s failed for good: %s", job.kind, job.id, job.last_error)
            _give_up(store, job, job.last_error)
    store.update(job)
    return True


def main() -> None:
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    store, llm = get_store(), get_llm()
    stopping = False

    def stop(*_):
        nonlocal stopping
        stopping = True

    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
    log.info("worker started; waiting for jobs")
    while not stopping:
        if not run_once(store, llm):
            time.sleep(POLL_SECONDS)
    log.info("worker stopped")


if __name__ == "__main__":
    main()
