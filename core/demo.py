"""Demo mode: clearly labelled sample candidates, so the HR dashboard is never empty in a demo.

The data is written by hand (no LLM call, no cost): short transcripts and ratings whose quotes
come from those transcripts, scored with the same `final_score` as real calls. Every demo
candidate has `is_demo=True`, "(demo)" in the name and an @example.com address; the dashboard
labels them, and the retention purge never deletes them.

    uv run python -m core.demo           add the demo candidates (skipped if already there)
    uv run python -m core.demo --remove  delete them, with all their records
"""

import sys
from datetime import timedelta

from core.applications import sync_roles
from core.config import get_settings
from core.models import (
    Actor,
    Application,
    ApplicationStatus,
    Call,
    Candidate,
    CompetencyScore,
    Evaluation,
    LogisticsStatus,
    TranscriptTurn,
    now,
)
from core.privacy import delete_application
from core.roles import load_role
from core.scoring import final_score
from core.store import Store, get_store

A, C = "agent", "candidate"

# Each candidate: turns as (speaker, phase, text); ratings as competency -> (rating, turn, quote,
# reasoning), where the quote is copied from that candidate turn.
DEMO = [
    {
        "name": "Meera Iyer (demo)",
        "location": "Pune",
        "status": ApplicationStatus.SHORTLISTED,
        "notice": 30,
        "turns": [
            (A, 1, "Hi Meera, this is Aria, an AI assistant. Is now a good time?"),
            (C, 1, "Yes, now works."),
            (A, 3, "Tell me about the RAG project on your resume. What was hard?"),
            (
                C,
                3,
                "Our support bot gave wrong answers on policy codes. I added BM25 next to the "
                "embeddings and chunked by headings, and recall at three went from 58 to 87 "
                "percent on a golden set of 300 questions.",
            ),
            (A, 3, "How did you ship it and know it kept working?"),
            (
                C,
                3,
                "I put it behind FastAPI in Docker on Cloud Run, with a nightly eval job that "
                "fails the build if recall drops more than two points.",
            ),
            (A, 3, "How do you use AI tools while you code?"),
            (
                C,
                3,
                "I let Copilot draft tests, but I review every diff and I wrote the retrieval "
                "code myself because the generated version leaked tenant data.",
            ),
            (A, 4, "What business result did it have?"),
            (C, 4, "Escalations to the support team fell by about a third in the first month."),
            (A, 5, "Tell me about a time you owned a problem end to end."),
            (
                C,
                5,
                "When the vendor API changed overnight I wrote the fix, told the team in the "
                "morning and added a contract test so it cannot surprise us again.",
            ),
        ],
        "ratings": {
            "C01": (4, 5, "FastAPI in Docker on Cloud Run", "Built and deployed the service."),
            "C02": (
                5,
                3,
                "added BM25 next to the embeddings and chunked by headings",
                "Hybrid retrieval with measured recall gains.",
            ),
            "C03": (4, 7, "I review every diff", "Uses AI tools with clear review habits."),
            "C04": (
                3,
                3,
                "Our support bot gave wrong answers on policy codes",
                "Framed the problem from the user's side.",
            ),
            "C05": (
                4,
                3,
                "recall at three went from 58 to 87 percent",
                "Measured the problem before and after.",
            ),
            "C06": (
                5,
                5,
                "a nightly eval job that fails the build if recall drops",
                "Automated quality gate in deployment.",
            ),
            "C07": (
                4,
                11,
                "I wrote the fix, told the team in the morning",
                "Took ownership without being asked.",
            ),
            "C08": (
                4,
                9,
                "Escalations to the support team fell by about a third",
                "Stated a business result with a number.",
            ),
            "C09": (None, None, None, ""),
        },
        "strengths": [
            ("Hybrid retrieval with measured recall gains on a golden set.", [3]),
            ("Ships with automated quality checks.", [5]),
        ],
        "concerns": [("Learning and collaboration was not discussed.", [])],
        "next": [("Ask how she works with product managers on scope.", [])],
    },
    {
        "name": "Arjun Rao (demo)",
        "location": "Bengaluru",
        "status": ApplicationStatus.SCORED,
        "notice": 60,
        "turns": [
            (A, 1, "Hi Arjun, this is Aria, an AI assistant. Is now a good time?"),
            (C, 1, "Sure."),
            (A, 3, "Tell me about the chatbot project on your resume."),
            (
                C,
                3,
                "I built a chatbot with LangChain and OpenAI that answers HR questions from "
                "PDFs using a vector database.",
            ),
            (A, 3, "What went wrong, and what did you change?"),
            (
                C,
                3,
                "Sometimes it made up answers, so I lowered the temperature and added "
                "'only answer from the context' to the prompt.",
            ),
            (A, 3, "How did you check that it got better?"),
            (C, 3, "I tried around twenty questions by hand and it looked better."),
            (A, 5, "Tell me about a time you owned a problem."),
            (C, 5, "When the demo broke before review I stayed late and fixed the PDF parsing."),
        ],
        "ratings": {
            "C01": (
                3,
                3,
                "I built a chatbot with LangChain and OpenAI",
                "Built a working app from libraries.",
            ),
            "C02": (
                3,
                5,
                "added 'only answer from the context' to the prompt",
                "Prompt-level fix; no retrieval changes.",
            ),
            "C04": (2, 3, "answers HR questions from PDFs", "Little on users or trade-offs."),
            "C05": (
                2,
                7,
                "I tried around twenty questions by hand",
                "Informal check, no measurement.",
            ),
            "C06": (2, 7, "it looked better", "No evaluation or monitoring described."),
            "C07": (3, 9, "I stayed late and fixed the PDF parsing", "Fixed a blocker himself."),
            "C03": (None, None, None, ""),
            "C08": (None, None, None, ""),
            "C09": (None, None, None, ""),
        },
        "strengths": [("Built a working document Q&A bot.", [3])],
        "concerns": [("Quality was checked by hand on about twenty questions.", [7])],
        "next": [("Ask how he would measure answer accuracy.", [7])],
    },
    {
        "name": "Sana Khan (demo)",
        "location": "Nagpur",
        "status": ApplicationStatus.SCORED,
        "notice": 15,
        "turns": [
            (A, 1, "Hi Sana, this is Aria, an AI assistant. Is now a good time?"),
            (C, 1, "Yes."),
            (A, 3, "Tell me about the invoice extraction project."),
            (
                C,
                3,
                "We pulled fields from scanned invoices. I compared a layout model with an LLM "
                "and picked the layout model because it was cheaper and accurate enough at "
                "96 percent.",
            ),
            (A, 3, "How did you deploy it?"),
            (
                C,
                3,
                "As a batch job on a small VM with a cron schedule, and failures go to a "
                "Slack channel.",
            ),
            (A, 3, "Do you use AI tools when coding?"),
            (C, 3, "Yes, for boilerplate. I always run the tests before I keep anything."),
            (A, 5, "What do you want to learn next?"),
            (
                C,
                5,
                "Evaluation of LLM outputs. I am doing a course and I ask our senior for "
                "reviews every week.",
            ),
        ],
        "ratings": {
            "C01": (
                3,
                5,
                "a batch job on a small VM with a cron schedule",
                "Simple, working deployment.",
            ),
            "C02": (
                3,
                3,
                "compared a layout model with an LLM",
                "Compared approaches on cost and accuracy.",
            ),
            "C03": (
                3,
                7,
                "I always run the tests before I keep anything",
                "Checks AI-written code with tests.",
            ),
            "C04": (
                4,
                3,
                "picked the layout model because it was cheaper and accurate enough",
                "Clear cost and quality trade-off.",
            ),
            "C05": (3, 3, "accurate enough at 96 percent", "Used a measured threshold."),
            "C06": (3, 5, "failures go to a Slack channel", "Basic alerting."),
            "C09": (
                4,
                9,
                "I ask our senior for reviews every week",
                "Seeks feedback and keeps learning.",
            ),
            "C07": (None, None, None, ""),
            "C08": (None, None, None, ""),
        },
        "strengths": [("Chose a model on cost and accuracy, with numbers.", [3])],
        "concerns": [("Ownership and business impact were not discussed.", [])],
        "next": [("Ask about a project she drove from start to finish.", [])],
    },
    {
        "name": "Rahul Verma (demo)",
        "location": "Delhi",
        "status": ApplicationStatus.NEEDS_REVIEW,
        "notice": 90,
        "end_reason": "stopped",
        "turns": [
            (A, 1, "Hi Rahul, this is Aria, an AI assistant. Is now a good time?"),
            (C, 1, "Yes, go ahead."),
            (A, 3, "Tell me about the recommendation project on your resume."),
            (
                C,
                3,
                "I trained a collaborative filtering model on purchase data and served it "
                "with Flask.",
            ),
            (A, 3, "What was the hardest part?"),
            (C, 3, "Sorry, I have to go now, something came up."),
        ],
        "ratings": {
            "C01": (3, 3, "served it with Flask", "Served a model behind an API."),
            "C02": (
                3,
                3,
                "trained a collaborative filtering model on purchase data",
                "Standard recommender approach.",
            ),
            **{
                c: (None, None, None, "") for c in ("C03", "C04", "C05", "C06", "C07", "C08", "C09")
            },
        },
        "review": [
            "The call ended early, so too little of the rubric was covered to score.",
            "Notice period of 90 days is above the role's 30 days.",
        ],
        "strengths": [("Has served a trained model behind an API.", [3])],
        "concerns": [("Call ended early; most skills were not discussed.", [5])],
        "next": [("Offer another call to finish the interview.", [5])],
    },
]

LOGISTICS = ("H01", "H02", "H03", "H04", "H05", "H06")


def _logistics(notice: int, location: str) -> dict:
    out = {h: {"status": "aligned", "note": ""} for h in LOGISTICS}
    out["H05"] = (
        {"status": "aligned", "note": f"{notice} days notice."}
        if notice <= 30
        else {"status": "not_aligned", "note": f"{notice} days notice; role needs 30."}
    )
    if location != "Pune":
        out["H02"] = {"status": "conditional", "note": f"Based in {location}; willing to move."}
    out["H07"] = {"status": "not_applicable", "note": ""}
    return out


def seed_demo(store: Store) -> int:
    """Add the demo candidates unless they are already there. Returns how many were added."""
    if any(c.is_demo for c in store.list(Candidate)):
        return 0
    role = next(r for r in sync_roles(store) if r.config_key == "ai_engineer")
    cfg = load_role("ai_engineer").config
    t0 = now() - timedelta(days=1)
    for n, d in enumerate(DEMO):
        cand = store.insert(
            Candidate(
                name=d["name"],
                email=f"demo{n + 1}@example.com",
                phone="9000000000",
                location=d["location"],
                is_demo=True,
            )
        )
        app = store.insert(
            Application(
                candidate_id=cand.id,
                role_id=role.id,
                status=d["status"],
                ai_screening_consent_at=t0,
                resume_text="(demo candidate: no resume file)",
                status_reason="Demo data"
                if d["status"] != ApplicationStatus.NEEDS_REVIEW
                else "Demo data: needs a person's check",
            )
        )
        call = store.insert(
            Call(
                application_id=app.id,
                started_at=t0 + timedelta(minutes=10 * n),
                ended_at=t0 + timedelta(minutes=10 * n + 8),
                end_reason=d.get("end_reason", "completed"),
                current_phase=6,
                collected_facts={"notice_days": d["notice"]},
            )
        )
        for i, (speaker, phase, text) in enumerate(d["turns"]):
            store.insert(
                TranscriptTurn(
                    call_id=call.id,
                    index=i,
                    speaker=speaker,
                    text=text,
                    phase=phase,
                    started_ms=i * 15_000,
                    ended_ms=i * 15_000 + 12_000,
                )
            )
        ratings = {cid: r[0] for cid, r in d["ratings"].items()}
        score, coverage = final_score(ratings, cfg.competency_weights, cfg.coverage_threshold_pct)
        logistics = _logistics(d["notice"], d["location"])
        review = d.get("review", [])
        ev = store.insert(
            Evaluation(
                application_id=app.id,
                call_id=call.id,
                final_score=score,
                coverage_pct=coverage,
                needs_review=bool(review) or score is None,
                review_reasons=review,
                logistics={h: LogisticsStatus(v["status"]) for h, v in logistics.items()},
                summary={
                    "strengths": [{"text": t, "turn_indices": i} for t, i in d["strengths"]],
                    "concerns": [{"text": t, "turn_indices": i} for t, i in d["concerns"]],
                    "next_round_questions": [{"text": t, "turn_indices": i} for t, i in d["next"]],
                    "logistics": logistics,
                    "call": {"end_reason": call.end_reason, "flags": []},
                },
                model="demo (hand-written)",
                prompt_version="demo",
                rubric_version="ai_engineer_v1",
            )
        )
        for cid, (rating, turn, quote, reasoning) in d["ratings"].items():
            store.insert(
                CompetencyScore(
                    evaluation_id=ev.id,
                    competency_id=cid,
                    rating=rating,
                    evidence=[{"turn_index": turn, "quote": quote}] if quote else [],
                    reasoning=reasoning,
                    confidence="medium" if rating else "low",
                    missing_information="" if rating else "Not discussed in the call.",
                )
            )
    return len(DEMO)


def remove_demo(store: Store) -> int:
    data_dir = get_settings().data_dir
    n = 0
    for cand in [c for c in store.list(Candidate) if c.is_demo]:
        for app in store.list(Application, candidate_id=cand.id):
            delete_application(
                store, data_dir, app.id, actor=Actor.SYSTEM, actor_name="demo",
                reason="demo data removed",
            )  # fmt: skip
            n += 1
    return n


if __name__ == "__main__":
    s = get_store()
    if "--remove" in sys.argv:
        print(f"removed {remove_demo(s)} demo application(s)")
    else:
        print(f"added {seed_demo(s)} demo candidate(s)")
