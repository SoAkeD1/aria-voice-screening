"""Rules for live calls: the time limit, rejoining, and cleaning up calls whose worker died."""

from datetime import timedelta

from core.evaluate import queue_scoring
from core.models import Actor, Application, ApplicationStatus, Call, now
from core.status import can_transition, transition
from core.store.base import Store

CALL_LIMIT_S = 12 * 60  # hard limit for one call
REJOIN_WINDOW_S = 10 * 60  # a dropped candidate may rejoin within this time
HEARTBEAT_STALE_S = 60  # no heartbeat for this long: the voice worker is gone


def active_call(store: Store, application_id: str) -> Call | None:
    """The call still in progress for this application, if any (one per application)."""
    live = [
        c
        for c in store.list(Call, application_id=application_id)
        if c.ended_at is None and c.channel != "text"
    ]
    if not live:
        return None
    call = max(live, key=lambda c: c.started_at or c.created_at)
    if _is_stale(call):
        return None
    return call


def _is_stale(call: Call) -> bool:
    t = now()
    started = call.started_at or call.created_at
    beat = call.heartbeat_at or started
    return (t - beat).total_seconds() > HEARTBEAT_STALE_S or (
        t - started
    ).total_seconds() > CALL_LIMIT_S + 60


def close_abandoned_calls(store: Store) -> int:
    """Calls whose voice worker stopped (crash, kill, power cut) without closing them: mark the
    call ended and the application incomplete with a clear reason. Returns how many."""
    closed = 0
    for call in store.list(Call):
        if call.ended_at is not None or call.channel == "text" or not _is_stale(call):
            continue
        call.ended_at = (call.heartbeat_at or call.started_at or now()) + timedelta(seconds=1)
        call.end_reason = "abandoned"
        store.update(call)
        app = store.get(Application, call.application_id)
        if app.status == ApplicationStatus.IN_CALL and can_transition(
            app.status, ApplicationStatus.INCOMPLETE, Actor.SYSTEM
        ):
            transition(
                store, app.id, ApplicationStatus.INCOMPLETE, actor=Actor.SYSTEM,
                actor_name="job-worker",
                reason="the call stopped unexpectedly on our side; the candidate can rejoin "
                "from their call link",
            )  # fmt: skip
            queue_scoring(store, call, ApplicationStatus.INCOMPLETE)
        closed += 1
    return closed
