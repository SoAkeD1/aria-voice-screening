import pytest

from core.models import Actor, Application, AuditLogEntry
from core.models import ApplicationStatus as S
from core.status import (
    HUMAN_ONLY_TARGETS,
    TRANSITIONS,
    IllegalTransition,
    can_transition,
    transition,
)
from core.store import JsonStore

MAIN_FLOW = [S.APPLIED, S.PREPARING, S.READY, S.IN_CALL, S.SCORING, S.SCORED]


@pytest.fixture
def store(tmp_path):
    return JsonStore(tmp_path)


def make_app(store, status=S.APPLIED):
    return store.insert(Application(candidate_id="c", role_id="r", status=status))


def move(store, app_id, target, actor=Actor.SYSTEM):
    return transition(store, app_id, target, actor=actor, actor_name="test")


def test_the_main_flow_works_end_to_end(store):
    app = make_app(store)
    for target in MAIN_FLOW[1:]:
        move(store, app.id, target)
    move(store, app.id, S.SHORTLISTED, actor=Actor.HUMAN)
    assert store.get(Application, app.id).status == S.SHORTLISTED


@pytest.mark.parametrize("target", sorted(HUMAN_ONLY_TARGETS))
def test_code_can_never_shortlist_or_reject(store, target):
    app = make_app(store, S.SCORED)
    with pytest.raises(IllegalTransition, match="only be done by: human"):
        move(store, app.id, target, actor=Actor.SYSTEM)
    assert store.get(Application, app.id).status == S.SCORED  # unchanged


def test_no_system_move_reaches_a_human_only_state():
    for (_, to), actors in TRANSITIONS.items():
        if to in HUMAN_ONLY_TARGETS:
            assert actors == {Actor.HUMAN}


@pytest.mark.parametrize(
    "current,target",
    [
        (S.APPLIED, S.IN_CALL),  # skipping preparation
        (S.APPLIED, S.SCORED),  # skipping the call
        (S.READY, S.SCORING),  # scoring without a call
        (S.IN_CALL, S.SHORTLISTED),  # deciding mid-call
        (S.PREPARING, S.SHORTLISTED),
        (S.SCORED, S.IN_CALL),  # going backwards without "request another call"
        (S.DECLINED, S.SCORING),
    ],
)
def test_illegal_moves_are_blocked_for_everyone(store, current, target):
    app = make_app(store, current)
    for actor in Actor:
        with pytest.raises(IllegalTransition, match=f"cannot move an application from {current}"):
            move(store, app.id, target, actor=actor)


def test_moving_to_the_same_status_is_not_allowed():
    for s in S:
        assert not can_transition(s, s, Actor.SYSTEM)
        assert not can_transition(s, s, Actor.HUMAN)


def test_every_status_can_be_reached_and_every_non_final_status_can_be_left():
    reachable = {S.APPLIED} | {to for (_, to) in TRANSITIONS}
    assert reachable == set(S)
    leavable = {frm for (frm, _) in TRANSITIONS}
    assert set(S) - leavable == set()  # even decisions can be changed by HR


def test_every_change_is_audit_logged(store):
    app = make_app(store)
    move(store, app.id, S.PREPARING)
    logs = store.list(AuditLogEntry, entity_id=app.id)
    assert len(logs) == 1
    assert logs[0].details == {"from": "applied", "to": "preparing", "reason": None}
    assert logs[0].actor == Actor.SYSTEM


def test_blocked_moves_are_not_logged(store):
    app = make_app(store)
    with pytest.raises(IllegalTransition):
        move(store, app.id, S.SCORED)
    assert store.list(AuditLogEntry) == []
