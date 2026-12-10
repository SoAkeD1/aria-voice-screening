"""What HR sees: ranked rows, one candidate in full, decisions, rating changes, CSV, webhook.

No web framework here; api/hr.py adds login and HTTP. Every HR action is written to the
audit log with the HR user's email.
"""

import csv
import io
from statistics import mean

from core.models import (
    Actor,
    Application,
    ApplicationStatus,
    AuditLogEntry,
    Call,
    Candidate,
    CompetencyScore,
    Evaluation,
    Role,
    TranscriptTurn,
)
from core.roles import load_role
from core.scoring import final_score
from core.status import transition
from core.store.base import Store

REVIEW = ApplicationStatus.NEEDS_REVIEW
SCORED_STATES = {
    ApplicationStatus.SCORED, ApplicationStatus.NEEDS_REVIEW,
    ApplicationStatus.SHORTLISTED, ApplicationStatus.NOT_SELECTED,
}  # fmt: skip
DECISIONS = {
    "shortlist": ApplicationStatus.SHORTLISTED,
    "not_selected": ApplicationStatus.NOT_SELECTED,
    "request_call": ApplicationStatus.READY,
    "mark_reviewed": ApplicationStatus.SCORED,
}
FLAG_BAD = {"not_aligned", "conditional", "not_confirmed"}


class ActionError(ValueError):
    pass


def latest_evaluation(store: Store, app_id: str) -> Evaluation | None:
    evs = store.list(Evaluation, application_id=app_id)
    return max(evs, key=lambda e: e.created_at) if evs else None


def _first(items: list[dict] | None) -> str:
    return items[0]["text"] if items else ""


def row(store: Store, app: Application) -> dict:
    cand = store.get(Candidate, app.candidate_id)
    role = store.get(Role, app.role_id)
    ev = latest_evaluation(store, app.id)
    scores = store.list(CompetencyScore, evaluation_id=ev.id) if ev else []
    ratings = {s.competency_id: s.rating for s in scores}
    summary = ev.summary if ev else {}
    logistics = summary.get("logistics", {})
    notice = store.get(Call, ev.call_id).collected_facts.get("notice_days") if ev else None
    return {
        "application_id": app.id,
        "name": cand.name,
        "is_demo": cand.is_demo,
        "role": role.title,
        "role_key": role.config_key,
        "status": app.status.value,
        "status_reason": app.status_reason,
        "score": ev.final_score if ev else None,
        "coverage_pct": ev.coverage_pct if ev else None,
        "ratings": ratings,
        "logistics": {k: v["status"] for k, v in logistics.items()},
        "flags": sorted(k for k, v in logistics.items() if v["status"] in FLAG_BAD),
        "notice_days": notice,
        "top_strength": _first(summary.get("strengths")),
        "top_concern": _first(summary.get("concerns")),
        "review_reasons": ev.review_reasons if ev else [],
        "scored_at": ev.created_at.isoformat() if ev else None,
    }


def rank_key(r: dict, tie_breakers: list[list[str]]):
    def group(ids: list[str]) -> float:
        given = [r["ratings"][c] for c in ids if r["ratings"].get(c) is not None]
        return mean(given) if given else -1

    return (-(r["score"] if r["score"] is not None else -1), *(-group(g) for g in tie_breakers))


def shortlist(
    store: Store,
    role_key: str | None = None,
    status: str | None = None,
    max_notice_days: int | None = None,
    flag: str | None = None,
) -> dict:
    """Ranked candidates, with needs-review in its own section. Logistics never change rank."""
    rows = []
    for app in store.list(Application):
        if app.status not in SCORED_STATES:
            continue
        r = row(store, app)
        if role_key and r["role_key"] != role_key:
            continue
        if status and r["status"] != status:
            continue
        if max_notice_days is not None and (
            r["notice_days"] is None or r["notice_days"] > max_notice_days
        ):
            continue
        if flag == "none" and r["flags"]:
            continue
        if flag and flag != "none" and flag not in r["flags"]:
            continue
        rows.append(r)
    ties = {key: load_role(key).config.tie_breakers for key in {r["role_key"] for r in rows}}
    rows.sort(key=lambda r: rank_key(r, ties[r["role_key"]]))
    review = [r for r in rows if r["status"] == REVIEW.value]
    ranked = [r for r in rows if r["status"] != REVIEW.value]
    for i, r in enumerate(ranked, 1):
        r["rank"] = i
    in_progress = [
        {"application_id": a.id, "name": store.get(Candidate, a.candidate_id).name,
         "status": a.status.value, "status_reason": a.status_reason}
        for a in store.list(Application) if a.status not in SCORED_STATES
    ]  # fmt: skip
    return {"needs_review": review, "ranked": ranked, "in_progress": in_progress}


def candidate_detail(store: Store, app_id: str) -> dict:
    app = store.get(Application, app_id)
    base = row(store, app)
    role = load_role(store.get(Role, app.role_id).config_key)
    ev = latest_evaluation(store, app.id)
    calls = sorted(
        (c for c in store.list(Call, application_id=app.id) if c.channel != "text"),
        key=lambda c: c.started_at or c.created_at,
    )
    call = store.get(Call, ev.call_id) if ev else (calls[-1] if calls else None)
    turns = (
        sorted(store.list(TranscriptTurn, call_id=call.id), key=lambda t: t.index) if call else []
    )
    scores = store.list(CompetencyScore, evaluation_id=ev.id) if ev else []
    names = {c.id: c.name for c in role.rubric.competencies}
    weights = role.config.competency_weights
    history = sorted(
        (a for a in store.list(AuditLogEntry, entity_id=app.id)), key=lambda a: a.created_at
    )
    return base | {
        "candidate": store.get(Candidate, app.candidate_id).model_dump(
            mode="json", include={"name", "email", "phone", "location", "is_demo"}
        ),
        "summary": ev.summary if ev else {},
        "evaluation": ev.model_dump(mode="json", exclude={"summary"}) if ev else None,
        "competencies": [
            {
                "id": s.id,
                "competency_id": s.competency_id,
                "name": names.get(s.competency_id, ""),
                "weight": weights.get(s.competency_id, 0),
                "rating": s.rating,
                "evidence": s.evidence,
                "reasoning": s.reasoning,
                "confidence": s.confidence,
                "missing_information": s.missing_information,
                "overridden_by_human": s.overridden_by_human,
                "override_reason": s.override_reason,
            }
            for s in sorted(scores, key=lambda s: s.competency_id)
        ],  # fmt: skip
        "call": None
        if call is None
        else {
            "id": call.id,
            "started_at": call.started_at,
            "ended_at": call.ended_at,
            "end_reason": call.end_reason,
            "recording": bool(call.recording_file),
            "recording_offset_ms": call.recording_offset_ms,
            "recording_consent_at": call.recording_consent_at,
            "flags": call.flags,
        },  # fmt: skip
        "transcript": [
            {
                "index": t.index,
                "speaker": t.speaker,
                "text": t.text,
                "phase": t.phase,
                "started_ms": t.started_ms,
                "ended_ms": t.ended_ms,
            }
            for t in turns
        ],  # fmt: skip
        "history": [
            {"at": a.created_at, "who": a.actor_name, "action": a.action, "details": a.details}
            for a in history
        ],
    }


def decide(store: Store, app_id: str, action: str, hr_email: str, reason: str = "") -> Application:
    target = DECISIONS.get(action)
    if target is None:
        raise ActionError(f"unknown action {action!r}")
    if action in ("not_selected", "request_call") and not reason.strip():
        raise ActionError("a reason is required for this action")
    return transition(
        store,
        app_id,
        target,
        actor=Actor.HUMAN,
        actor_name=hr_email,
        reason=reason.strip() or action,
    )


def override_rating(
    store: Store, score_id: str, rating: int | None, reason: str, hr_email: str
) -> Evaluation:
    """HR changes one rating. A reason is required; the final score is recalculated."""
    if not reason.strip():
        raise ActionError("a reason is required to change a rating")
    if rating is not None and not 1 <= rating <= 5:
        raise ActionError("rating must be 1 to 5, or empty for not evaluated")
    score = store.get(CompetencyScore, score_id)
    ev = store.get(Evaluation, score.evaluation_id)
    app = store.get(Application, ev.application_id)
    if app.status not in SCORED_STATES:
        raise ActionError("this application has no evaluation to change")
    before = score.rating
    score.rating, score.overridden_by_human, score.override_reason = rating, True, reason.strip()
    store.update(score)
    cfg = load_role(store.get(Role, app.role_id).config_key).config
    ratings = {s.competency_id: s.rating for s in store.list(CompetencyScore, evaluation_id=ev.id)}
    old_score = ev.final_score
    ev.final_score, ev.coverage_pct = final_score(
        ratings, cfg.competency_weights, cfg.coverage_threshold_pct
    )
    store.update(ev)
    store.insert(
        AuditLogEntry(
            actor=Actor.HUMAN, actor_name=hr_email, action="rating_override",
            entity=Application.collection, entity_id=app.id,
            details={"competency": score.competency_id, "from": before, "to": rating,
                     "reason": reason.strip(), "score_from": old_score, "score_to": ev.final_score},
        )
    )  # fmt: skip
    return ev


CSV_COLUMNS = [
    "rank", "name", "role", "status", "score", "coverage_pct", "flags", "notice_days",
    "top_strength", "top_concern", "application_id",
]  # fmt: skip


def to_csv(listing: dict) -> str:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=CSV_COLUMNS, extrasaction="ignore")
    w.writeheader()
    for r in listing["needs_review"] + listing["ranked"]:
        out = r | {"flags": " ".join(r["flags"]), "rank": r.get("rank", "review")}
        # Spreadsheet formula injection: a cell starting with = + - @ would run as a formula.
        out = {
            k: (f"'{v}" if isinstance(v, str) and v[:1] in "=+-@" else v) for k, v in out.items()
        }
        w.writerow(out)
    return buf.getvalue()


def webhook_payload(store: Store, app_id: str) -> dict:
    r = row(store, store.get(Application, app_id))
    keep = ("application_id", "name", "role", "status", "score", "coverage_pct", "flags",
            "logistics", "notice_days", "top_strength", "top_concern", "scored_at")  # fmt: skip
    return {"event": "candidate_scored", "candidate": {k: r[k] for k in keep}}
