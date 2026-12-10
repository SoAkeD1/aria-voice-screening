"""Deleting candidate data: on request ("delete this candidate") and after the retention period.

Deletion removes everything that belongs to the application: the resume file, question plan,
calls, the call audio, transcripts, latency logs, evaluations, ratings, pending jobs and the
audit entries about it (they can hold HR reasons that quote the candidate). The candidate record
goes too, unless they have another application. One audit entry is left that says a deletion
happened, by whom and why, with no personal data in it.
"""

from datetime import timedelta
from pathlib import Path

from core.files import LocalFileStore
from core.models import (
    Actor,
    Application,
    AuditLogEntry,
    Call,
    Candidate,
    CompetencyScore,
    Evaluation,
    Job,
    JobStatus,
    QuestionPlan,
    TranscriptTurn,
    now,
)
from core.store.base import Store


def _unlink_inside(root: Path, rel: str | None) -> None:
    if not rel:
        return
    root = Path(root).resolve()
    path = (root / rel).resolve()
    if root in path.parents:
        path.unlink(missing_ok=True)


def delete_application(
    store: Store,
    data_dir: Path,
    application_id: str,
    *,
    actor: Actor,
    actor_name: str,
    reason: str,
) -> dict[str, int]:
    """Remove the application and everything linked to it. Returns counts of what was deleted.
    Raises NotFound if it does not exist."""
    files = LocalFileStore(data_dir)
    counts: dict[str, int] = {}

    def gone(kind: str, n: int = 1) -> None:
        counts[kind] = counts.get(kind, 0) + n

    with store.lock(f"application-{application_id}"):
        app = store.get(Application, application_id)
        deleted_ids = {app.id}

        if app.resume_file:
            files.delete(app.resume_file)
            gone("files")
        for plan in store.list(QuestionPlan, application_id=app.id):
            store.delete(QuestionPlan, plan.id)
            gone("question_plans")

        for call in store.list(Call, application_id=app.id):
            deleted_ids.add(call.id)
            if call.recording_file:
                _unlink_inside(data_dir, call.recording_file)
                gone("files")
            _unlink_inside(data_dir, f"latency/{call.id}.jsonl")
            for turn in store.list(TranscriptTurn, call_id=call.id):
                store.delete(TranscriptTurn, turn.id)
                gone("transcript_turns")
            store.delete(Call, call.id)
            gone("calls")

        for ev in store.list(Evaluation, application_id=app.id):
            deleted_ids.add(ev.id)
            for cs in store.list(CompetencyScore, evaluation_id=ev.id):
                deleted_ids.add(cs.id)
                store.delete(CompetencyScore, cs.id)
                gone("competency_scores")
            store.delete(Evaluation, ev.id)
            gone("evaluations")

        for job in store.list(Job):
            p = job.payload
            if p.get("application_id") == app.id or p.get("call_id") in deleted_ids:
                store.delete(Job, job.id)
                gone("jobs")

        for entry in store.list(AuditLogEntry):
            if entry.entity_id in deleted_ids:
                store.delete(AuditLogEntry, entry.id)
                gone("audit_entries")

        store.delete(Application, app.id)
        gone("applications")
        if not store.list(Application, candidate_id=app.candidate_id):
            try:
                store.delete(Candidate, app.candidate_id)
                gone("candidates")
            except LookupError:
                pass

        store.insert(
            AuditLogEntry(
                actor=actor,
                actor_name=actor_name,
                action="application_deleted",
                entity=Application.collection,
                entity_id=app.id,
                details={"reason": reason, "deleted": counts},
            )
        )
    return counts


# An application with a job still queued or running is in use; its turn comes later.
_OPEN_JOBS = {JobStatus.QUEUED, JobStatus.RUNNING}


def purge_expired(store: Store, data_dir: Path, retention_days: int) -> int:
    """Delete applications whose last change is older than `retention_days`. 0 turns it off."""
    if retention_days <= 0:
        return 0
    cutoff = now() - timedelta(days=retention_days)
    n = 0
    for app in store.list(Application):
        if app.updated_at >= cutoff:
            continue
        try:
            if store.get(Candidate, app.candidate_id).is_demo:
                continue  # labelled demo data stays so the dashboard is never empty
        except LookupError:
            pass
        busy = any(
            j.status in _OPEN_JOBS and j.payload.get("application_id") == app.id
            for j in store.list(Job)
        )
        if busy:
            continue
        delete_application(
            store,
            data_dir,
            app.id,
            actor=Actor.SYSTEM,
            actor_name="job-worker",
            reason=f"retention period of {retention_days} days ended",
        )
        n += 1
    return n
