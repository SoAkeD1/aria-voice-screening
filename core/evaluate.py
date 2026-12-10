"""The scoring job: turn a finished call into an Evaluation for HR.

Queued when a call ends: at once for a completed call, and 30 minutes later for an incomplete
one (the candidate may still rejoin or retake the call from their link in that time). Safe to
run twice: an evaluation that already exists for the call is reused.
"""

from datetime import timedelta

from core.config import get_settings
from core.interview.analysis import Facts
from core.llm import LLM
from core.logistics import LogisticsFacts, evaluate_logistics
from core.models import (
    Actor,
    Application,
    ApplicationStatus,
    Call,
    Candidate,
    CompetencyScore,
    Evaluation,
    QuestionPlan,
    Role,
    TranscriptTurn,
    now,
)
from core.roles import load_role
from core.scoring import (
    PROMPT_VERSION,
    SUMMARY_PROMPT_VERSION,
    Turn,
    final_score,
    redact,
    score_competencies,
    scoring_view,
    summarise,
)
from core.status import transition
from core.store.base import Store

SCORE_JOB = "score_call"
WEBHOOK_JOB = "send_webhook"
INCOMPLETE_DELAY = timedelta(minutes=30)


def queue_scoring(store: Store, call: Call, status: ApplicationStatus) -> None:
    if status == ApplicationStatus.SCORING:
        run_after = now()
    elif status == ApplicationStatus.INCOMPLETE:
        run_after = now() + INCOMPLETE_DELAY
    else:
        return  # rescheduled, declined: nothing to score
    store.enqueue_job(
        SCORE_JOB, {"application_id": call.application_id, "call_id": call.id},
        idempotency_key=f"score:{call.id}", run_after=run_after,
    )  # fmt: skip


def logistics_facts(collected: dict) -> LogisticsFacts:
    f = Facts.model_validate(collected or {})

    def yes_no(v: bool | None):
        return None if v is None else ("yes" if v else "no")

    return LogisticsFacts(
        experience_months=f.experience_months,
        city=f.location,
        accepts_office_days=yes_no(f.hybrid_ok),
        expected_ctc_lpa_min=f.expected_ctc_lpa,
        expected_ctc_lpa_max=f.expected_ctc_lpa,
        notice_days=f.notice_days,
        early_release=yes_no(f.early_release_possible),
        joining_days=f.joining_in_days,
    )


def role_needs_text(cfg) -> str:
    """What the role needs, as the scorer sees it. Shared with the Phase 8 evaluation."""
    return f"{cfg.title} ({cfg.experience_label}). {cfg.job_description}\nMust-have: " + ", ".join(
        cfg.must_have_skills
    )


def redaction_terms(store: Store, app: Application) -> tuple[list[str], list[str]]:
    cand = store.get(Candidate, app.candidate_id)
    role = load_role(store.get(Role, app.role_id).config_key)
    return scoring_redaction_terms(cand.name, cand.location, role.config)


def scoring_redaction_terms(name: str, location: str, cfg) -> tuple[list[str], list[str]]:
    """Names and places to hide from the scorer. The office city is hidden too, always: hiding
    it only when the candidate lives there would tell the scorer who lives near the office."""
    names = [name, *name.split()]
    office = cfg.logistics_rules
    places = [p for p in (location, office.office_city, office.office_area) if p]
    return names, places


def score_call(store: Store, application_id: str, call_id: str, llm: LLM, model: str) -> None:
    app = store.get(Application, application_id)
    call = store.get(Call, call_id)
    calls = [c for c in store.list(Call, application_id=app.id) if c.channel != "text"]
    newer = [
        c for c in calls if (c.started_at or c.created_at) > (call.started_at or call.created_at)
    ]
    if newer or app.status not in (ApplicationStatus.SCORING, ApplicationStatus.INCOMPLETE):
        return  # a later call replaced this one, or someone already moved the application on
    if app.status == ApplicationStatus.INCOMPLETE:
        transition(
            store, app.id, ApplicationStatus.SCORING, actor=Actor.SYSTEM, actor_name="scorer",
            reason="scoring what the incomplete call covered",
        )  # fmt: skip

    existing = store.list(Evaluation, call_id=call.id)
    evaluation = existing[0] if existing else _evaluate(store, app, call, llm, model)

    target = ApplicationStatus.NEEDS_REVIEW if evaluation.needs_review else ApplicationStatus.SCORED
    reason = "; ".join(evaluation.review_reasons[:3]) if evaluation.needs_review else "scored"
    transition(store, app.id, target, actor=Actor.SYSTEM, actor_name="scorer", reason=reason[:300])
    if get_settings().webhook_url:
        store.enqueue_job(
            WEBHOOK_JOB, {"application_id": app.id}, idempotency_key=f"webhook:{evaluation.id}"
        )


def send_webhook(store: Store, application_id: str, url: str, timeout: float = 10) -> None:
    """POST the scored candidate to the configured URL. A failure raises, so the job retries."""
    import json
    import urllib.request

    from core.dashboard import webhook_payload

    body = json.dumps(webhook_payload(store, application_id), default=str).encode()
    req = urllib.request.Request(
        url, data=body, method="POST", headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=timeout) as res:  # noqa: S310 (URL is from config)
        if not 200 <= res.status < 300:
            raise RuntimeError(f"webhook answered {res.status}")


def _evaluate(store: Store, app: Application, call: Call, llm: LLM, model: str) -> Evaluation:
    role = load_role(store.get(Role, app.role_id).config_key)
    cfg, rubric = role.config, role.rubric
    names, places = redaction_terms(store, app)
    rows = sorted(store.list(TranscriptTurn, call_id=call.id), key=lambda t: t.index)
    turns = scoring_view(
        [Turn(t.index, t.speaker, redact(t.text, names, places), t.phase) for t in rows]
    )

    reasons: list[str] = []
    technical = [t for t in turns if t.speaker == "candidate" and t.phase >= 3]
    if technical:
        results = score_competencies(
            llm, model, rubric, cfg.competency_weights, turns, role_needs_text(cfg)
        )
        summary, summary_notes = summarise(llm, model, turns, results)
        reasons += summary_notes
    else:  # the call ended before any technical question: nothing to rate, no LLM calls
        results, summary = [], {}
        reasons.append("no technical answers in this call")

    ratings = {r.competency_id: r.rating for r in results}
    score, coverage = final_score(ratings, cfg.competency_weights, cfg.coverage_threshold_pct)
    problems = [p for r in results for p in r.review_reasons]  # quotes, disagreement
    reasons += problems
    if score is None:
        reasons.insert(
            0,
            f"rated competencies cover {coverage}% of the weight (needs {cfg.coverage_threshold_pct}%)",
        )

    flags = evaluate_logistics(logistics_facts(call.collected_facts), cfg.logistics_rules)
    summary["logistics"] = {
        cid: {"status": f.status.value, "note": f.note} for cid, f in flags.items()
    }
    summary["call"] = {"end_reason": call.end_reason, "flags": call.flags}
    plan = store.list(QuestionPlan, application_id=app.id)
    if plan and plan[0].plan.get("dropped"):
        summary["resume_claims_dropped"] = len(plan[0].plan["dropped"])

    evaluation = store.insert(
        Evaluation(
            application_id=app.id, call_id=call.id, final_score=score, coverage_pct=coverage,
            needs_review=score is None or bool(problems),
            review_reasons=reasons, logistics={cid: f.status for cid, f in flags.items()},
            summary=summary, model=model,
            prompt_version=f"{PROMPT_VERSION}+{SUMMARY_PROMPT_VERSION}", rubric_version=rubric.version,
        )
    )  # fmt: skip
    for r in results:
        store.insert(
            CompetencyScore(
                evaluation_id=evaluation.id, competency_id=r.competency_id, rating=r.rating,
                evidence=r.evidence, reasoning=r.reasoning, confidence=r.confidence,
                missing_information=r.missing_information,
            )
        )  # fmt: skip
    return evaluation
