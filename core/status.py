"""Application status flow, enforced in code.

Main flow:  applied -> preparing -> ready -> in_call -> scoring -> scored -> shortlisted / not_selected
Side states: rescheduled, declined, incomplete, needs_review, failed

Every allowed move is listed in TRANSITIONS with who may make it. Anything not listed is blocked.
Only a human can set `shortlisted` or `not_selected`: Aria ranks and explains, a person decides.
Every change is written to the audit log.
"""

from core.models import Actor, Application, AuditLogEntry
from core.models import ApplicationStatus as S
from core.store.base import Store

SYS = frozenset({Actor.SYSTEM})
HUMAN = frozenset({Actor.HUMAN})
BOTH = SYS | HUMAN

# (from, to) -> who may make that move
TRANSITIONS: dict[tuple[S, S], frozenset[Actor]] = {
    # main flow (code moves the application along)
    (S.APPLIED, S.PREPARING): SYS,
    (S.PREPARING, S.READY): SYS,
    (S.READY, S.IN_CALL): SYS,
    (S.IN_CALL, S.SCORING): SYS,
    (S.SCORING, S.SCORED): SYS,
    # the decision (people only)
    (S.SCORED, S.SHORTLISTED): HUMAN,
    (S.SCORED, S.NOT_SELECTED): HUMAN,
    (S.NEEDS_REVIEW, S.SHORTLISTED): HUMAN,
    (S.NEEDS_REVIEW, S.NOT_SELECTED): HUMAN,
    (S.SHORTLISTED, S.NOT_SELECTED): HUMAN,  # HR may change their mind
    (S.NOT_SELECTED, S.SHORTLISTED): HUMAN,
    # side states during preparation and the call
    (S.APPLIED, S.FAILED): SYS,
    (S.PREPARING, S.FAILED): SYS,
    (S.READY, S.RESCHEDULED): SYS,  # candidate said now is not a good time
    (S.READY, S.DECLINED): SYS,  # candidate declined before the call began
    (S.IN_CALL, S.RESCHEDULED): SYS,
    (S.IN_CALL, S.DECLINED): SYS,  # refused recording or chose to stop
    (S.IN_CALL, S.INCOMPLETE): SYS,  # dropped and did not rejoin in time
    (S.IN_CALL, S.FAILED): SYS,  # provider failure we could not recover from
    (S.RESCHEDULED, S.READY): SYS,  # the rescheduled time arrived
    (S.INCOMPLETE, S.SCORING): SYS,  # score what was covered (ratings may be null)
    (S.SCORING, S.NEEDS_REVIEW): SYS,  # quotes failed checks, ratings disagreed, low coverage
    (S.SCORING, S.FAILED): SYS,
    (S.FAILED, S.PREPARING): SYS,  # retry after a failure before the call
    # human follow-up
    (S.NEEDS_REVIEW, S.SCORED): HUMAN,  # reviewer resolved the issue
    (S.SCORED, S.NEEDS_REVIEW): HUMAN,  # reviewer wants a second look
    (S.SCORED, S.READY): HUMAN,  # "request another call"
    (S.NEEDS_REVIEW, S.READY): HUMAN,
    # A call cut short (technical problem, dropped line) may be taken again from the private call
    # link, so the candidate is not stuck waiting for HR.
    (S.INCOMPLETE, S.READY): BOTH,
    (S.DECLINED, S.READY): HUMAN,  # e.g. candidate asked HR for another chance
    (S.RESCHEDULED, S.DECLINED): BOTH,
    (S.FAILED, S.READY): HUMAN,
}

HUMAN_ONLY_TARGETS = frozenset({S.SHORTLISTED, S.NOT_SELECTED})


class IllegalTransition(ValueError):
    pass


def can_transition(current: S, target: S, actor: Actor) -> bool:
    return actor in TRANSITIONS.get((current, target), frozenset())


def check_transition(current: S, target: S, actor: Actor) -> None:
    allowed = TRANSITIONS.get((current, target))
    if allowed is None:
        raise IllegalTransition(f"cannot move an application from {current} to {target}")
    if actor not in allowed:
        who = " or ".join(sorted(a.value for a in allowed))
        raise IllegalTransition(f"{current} -> {target} can only be done by: {who}")


def transition(
    store: Store,
    application_id: str,
    target: S,
    *,
    actor: Actor,
    actor_name: str,
    reason: str | None = None,
) -> Application:
    """Move an application to `target`, or raise IllegalTransition. Logs every change."""
    with store.lock(f"application-{application_id}"):
        app = store.get(Application, application_id)
        previous = app.status
        check_transition(previous, target, actor)
        app.status = target
        app.status_reason = reason
        store.update(app)
        store.insert(
            AuditLogEntry(
                actor=actor,
                actor_name=actor_name,
                action="status_change",
                entity=Application.collection,
                entity_id=app.id,
                details={"from": previous.value, "to": target.value, "reason": reason},
            )
        )
    return app
