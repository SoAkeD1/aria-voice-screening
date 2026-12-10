"""Phase 6: scoring. Final-score answers below were calculated by hand."""

import pytest

from core.evaluate import SCORE_JOB, queue_scoring, score_call
from core.llm import FakeLLM
from core.models import (
    Application,
    ApplicationStatus,
    Call,
    Candidate,
    CompetencyScore,
    Evaluation,
    Job,
    QuestionPlan,
    Role,
    TranscriptTurn,
    now,
)
from core.roles import load_role
from core.scoring import (
    PROMPT_VERSION,
    Rating,
    RatingSet,
    Summary,
    Turn,
    final_score,
    median_rating,
    quote_ok,
    redact,
    score_competencies,
    scoring_view,
    to_100,
)
from core.store import JsonStore

ROLE = load_role("ai_engineer")
WEIGHTS = ROLE.config.competency_weights  # C01 15, C02 15, C03 10, C04 15, C05 10, C06 15,
# C07 10, C08 5, C09 5 = 100

# --------------------------------------------------------------------------- arithmetic


def test_rating_to_100():
    assert [to_100(r) for r in (1, 2, 3, 4, 5)] == [0, 25, 50, 75, 100]


def test_final_score_all_rated_by_hand():
    ratings = dict.fromkeys(WEIGHTS, 3) | {"C01": 5, "C02": 4}
    # C01 100*15=1500, C02 75*15=1125, the other 70 weight at 50 = 3500. 6125/100 = 61.25
    assert final_score(ratings, WEIGHTS, 70) == (61.2, 100.0)  # round half to even at 1 dp


def test_final_score_leaves_out_unrated_by_hand():
    ratings = {"C01": 4, "C02": 4, "C04": 2, "C05": 3, "C06": 5, "C03": None, "C07": None}
    # covered weight 15+15+15+10+15 = 70 -> exactly the 70% threshold
    # 75*15 + 75*15 + 25*15 + 50*10 + 100*15 = 1125+1125+375+500+1500 = 4625; 4625/70 = 66.07
    assert final_score(ratings, WEIGHTS, 70) == (66.1, 70.0)


def test_final_score_below_coverage_gives_none():
    ratings = {"C01": 5, "C02": 5, "C04": 5, "C05": 5}  # 55% of the weight
    assert final_score(ratings, WEIGHTS, 70) == (None, 55.0)
    assert final_score({}, WEIGHTS, 70) == (None, 0.0)


def test_median_and_disagreement():
    assert median_rating([3, 4, 4]) == (4, False)
    assert median_rating([2, 4, 3]) == (3, True)  # spread of 2 -> review
    assert median_rating([None, None, None]) == (None, False)
    assert median_rating([None, 4, None]) == (None, True)  # one run saw evidence: look
    assert median_rating([None, 4, 3]) == (3, False)  # median_low of the two given


# --------------------------------------------------------------------------- redaction & quotes


def test_redaction_removes_name_gender_location_and_college():
    text = (
        "Hi Riya Kapoor. She studied at Visvesvaraya National Institute of Technology and "
        "IIT Bombay, lives in Nagpur, and Mr Sharma said her code was fine."
    )
    out = redact(text, ["Riya Kapoor", "Riya", "Kapoor"], ["Nagpur"])
    for gone in ("Riya", "Kapoor", "She ", "Visvesvaraya", "IIT", "Nagpur", "Mr", " her "):
        assert gone not in out, (gone, out)
    assert "[candidate]" in out and "[college]" in out and "[location]" in out


TURNS = [
    Turn(0, "agent", "What was the hardest part of the project?", 3),
    Turn(1, "candidate", "Retrieval kept missing the policy section, so I chunked by headings.", 3),
]
BY_INDEX = {t.index: t for t in TURNS}


def test_quote_must_be_the_candidates_words_in_the_cited_turn():
    assert quote_ok("so I chunked by headings", 1, BY_INDEX)
    assert quote_ok("Retrieval kept missing the policy section", 1, BY_INDEX)  # punctuation ok
    assert not quote_ok("so I chunked by headings", 0, BY_INDEX)  # wrong turn
    assert not quote_ok("hardest part of the project", 0, BY_INDEX)  # Aria's words
    assert not quote_ok("I chunked by semantic headings", 1, BY_INDEX)  # altered
    assert not quote_ok("headings", 1, BY_INDEX)  # too short to be evidence
    assert not quote_ok("so I chunked by headings", 9, BY_INDEX)  # no such turn


# --------------------------------------------------------------------------- with a fake LLM


def rater(per_call):
    """per_call: list of {competency_id: (rating, quote, turn)}; one entry per LLM call."""
    calls = list(per_call)

    def respond(schema, system, prompt):
        if schema is Summary:
            return {
                "strengths": [{"text": "Explained a retrieval fix.", "turn_indices": [1]}],
                "concerns": [{"text": "Invented claim.", "turn_indices": [0]}],  # Aria's turn
                "next_round_questions": [],
            }
        assert schema is RatingSet
        spec = calls.pop(0) if calls else {}
        ratings = []
        for cid, (rating, quote, turn) in spec.items():
            ev = [{"turn_index": turn, "quote": quote}] if quote else []
            ratings.append(
                Rating(competency_id=cid, rating=rating, evidence=ev, reasoning="r").model_dump()
            )
        return {"ratings": ratings}

    return FakeLLM(respond), calls


GOOD = ("so I chunked by headings", 1)


def test_three_runs_median_and_valid_quotes():
    llm, _ = rater([{"C01": (3, *GOOD)}, {"C01": (4, *GOOD)}, {"C01": (4, *GOOD)}])
    [r] = score_competencies(llm, "m", ROLE.rubric, {"C01": 15}, TURNS, "needs")
    assert r.rating == 4 and r.runs == [3, 4, 4] and not r.review_reasons
    assert r.evidence == [{"turn_index": 1, "quote": "so I chunked by headings"}]


def test_bad_quote_is_retried_once_then_dropped():
    bad = ("I built a knowledge graph", 1)
    # run 1: bad, retry bad -> no rating. runs 2 and 3: bad then fixed on retry.
    llm, left = rater(
        [{"C01": (5, *bad)}, {"C01": (5, *bad)}, {"C01": (4, *bad)}, {"C01": (4, *GOOD)},
         {"C01": (4, *bad)}, {"C01": (4, *GOOD)}]
    )  # fmt: skip
    [r] = score_competencies(llm, "m", ROLE.rubric, {"C01": 15}, TURNS, "needs")
    assert not left  # exactly 6 calls: 3 runs + 3 retries
    assert r.runs == [None, 4, 4] and r.rating == 4
    assert any("quote not found" in x for x in r.review_reasons)


def test_disagreeing_runs_go_to_review():
    llm, _ = rater([{"C01": (2, *GOOD)}, {"C01": (4, *GOOD)}, {"C01": (3, *GOOD)}])
    [r] = score_competencies(llm, "m", ROLE.rubric, {"C01": 15}, TURNS, "needs")
    assert r.rating == 3 and any("disagree" in x for x in r.review_reasons)


def test_per_competency_mode_makes_one_request_each():
    seen = []

    def respond(schema, system, prompt):
        seen.append(prompt.split("Rate these competencies: ")[1].split(".")[0])
        return {"ratings": []}

    score_competencies(FakeLLM(respond), "m", ROLE.rubric, {"C01": 15, "C02": 15}, TURNS, "n",
                       batched=False)  # fmt: skip
    assert seen == ["C01", "C02"] * 3


# --------------------------------------------------------------------------- the job


@pytest.fixture
def stored(tmp_path):
    store = JsonStore(tmp_path)
    role = store.insert(Role(config_key="ai_engineer", title="AI Engineer"))
    cand = store.insert(Candidate(name="Riya Kapoor", email="r@x.com", phone="9876543210",
                                  location="Nagpur"))  # fmt: skip
    app = store.insert(Application(candidate_id=cand.id, role_id=role.id,
                                   status=ApplicationStatus.SCORING))  # fmt: skip
    store.insert(QuestionPlan(application_id=app.id, plan={}, model="f", prompt_version="x"))
    call = store.insert(Call(application_id=app.id, started_at=now(), ended_at=now(),
                             end_reason="completed",
                             collected_facts={"location": "Pune", "notice_days": 30}))  # fmt: skip
    for t in TURNS:
        store.insert(TranscriptTurn(call_id=call.id, index=t.index, speaker=t.speaker,
                                    text=t.text, phase=t.phase))  # fmt: skip
    return store, app, call


def all_rated(rating):
    return dict.fromkeys(WEIGHTS, (rating, *GOOD))


def test_score_job_saves_evaluation_and_moves_to_scored(stored):
    store, app, call = stored
    llm, _ = rater([all_rated(4)] * 3)
    score_call(store, app.id, call.id, llm, "gemini-test")
    [ev] = store.list(Evaluation, call_id=call.id)
    assert ev.final_score == 75.0 and ev.coverage_pct == 100.0 and not ev.needs_review
    assert ev.model == "gemini-test" and ev.rubric_version == "ai_engineer_v1"
    assert ev.prompt_version.startswith(PROMPT_VERSION)
    assert len(store.list(CompetencyScore, evaluation_id=ev.id)) == len(WEIGHTS)
    assert ev.summary["strengths"][0]["turn_indices"] == [1]
    assert ev.summary["concerns"] == []  # its only citation was Aria's turn: dropped
    assert ev.logistics["H05"] == "aligned" and ev.logistics["H06"] == "not_confirmed"
    assert store.get(Application, app.id).status == ApplicationStatus.SCORED
    score_call(store, app.id, call.id, llm, "gemini-test")  # running twice changes nothing
    assert len(store.list(Evaluation, call_id=call.id)) == 1


def test_incomplete_call_gets_null_ratings_not_low_ones(stored):
    store, app, call = stored
    app.status = ApplicationStatus.INCOMPLETE
    store.update(app)
    for t in store.list(TranscriptTurn, call_id=call.id):
        t.phase = 2  # the call ended during logistics
        store.update(t)

    def no_llm(*a):
        raise AssertionError("no LLM calls when there is nothing technical to rate")

    score_call(store, app.id, call.id, FakeLLM(no_llm), "m")
    [ev] = store.list(Evaluation, call_id=call.id)
    assert ev.final_score is None and ev.coverage_pct == 0.0 and ev.needs_review
    assert store.get(Application, app.id).status == ApplicationStatus.NEEDS_REVIEW


def test_low_coverage_goes_to_review(stored):
    store, app, call = stored
    llm, _ = rater([{"C01": (4, *GOOD), "C02": (4, *GOOD)}] * 3)  # 30% of the weight
    score_call(store, app.id, call.id, llm, "m")
    [ev] = store.list(Evaluation, call_id=call.id)
    assert ev.final_score is None and ev.coverage_pct == 30.0 and ev.needs_review
    assert "cover 30.0%" in ev.review_reasons[0]


def test_scoring_is_queued_when_a_call_ends(stored):
    store, app, call = stored
    queue_scoring(store, call, ApplicationStatus.SCORING)
    queue_scoring(store, call, ApplicationStatus.SCORING)  # idempotent
    jobs = store.list(Job, kind=SCORE_JOB)
    assert len(jobs) == 1 and jobs[0].payload == {"application_id": app.id, "call_id": call.id}
    queue_scoring(store, call, ApplicationStatus.DECLINED)
    assert len(store.list(Job, kind=SCORE_JOB)) == 1


def test_colleges_are_hidden_without_eating_nearby_words():
    assert redact("I'm in Latur, I studied at Shri Shivaji College Latur and joined", [], []) == (
        "I'm in Latur, I studied at [college] and joined"
    )
    assert (
        redact("Pune. DY Patil College of Engineering.", [], ["Pune"]) == "[location]. [college]."
    )
    assert redact("Panjab University I joined", [], []) == "[college] I joined"
    assert redact("I started right after VJTI Mumbai", [], []) == "I started right after [college]"
    assert redact("D.Y. Patil University", [], []) == "[college]"


def test_office_city_is_always_hidden():
    from core.evaluate import scoring_redaction_terms
    from core.roles import load_role

    cfg = load_role("ai_engineer").config
    _, near = scoring_redaction_terms("Meera Iyer", "Pune", cfg)
    _, far = scoring_redaction_terms("Rohit", "Latur", cfg)
    line = "three days a week from our Hinjawadi office in Pune"
    assert redact(line, [], near) == redact(line, [], far)


def test_scorer_never_sees_phase_1_2_answers():
    turns = [
        Turn(0, "agent", "Where are you based?", 2),
        Turn(1, "candidate", "Nagpur, VNIT, expecting 13 LPA", 2),
        Turn(2, "candidate", "I added BM25 next to embeddings", 3),
    ]
    view = scoring_view(turns)
    assert view[0].text == "Where are you based?"
    assert "VNIT" not in view[1].text and "LPA" not in view[1].text
    assert view[2].text == "I added BM25 next to embeddings"
