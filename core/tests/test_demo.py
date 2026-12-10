"""Phase 9: demo candidates are labelled, consistent with the real scoring rules, and removable."""

from core.dashboard import candidate_detail, shortlist
from core.demo import DEMO, remove_demo, seed_demo
from core.models import Application, Candidate, CompetencyScore, Evaluation, TranscriptTurn
from core.scoring import Turn, quote_ok
from core.store import JsonStore


def test_demo_candidates_are_labelled_and_quotes_are_real(tmp_path, monkeypatch):
    store = JsonStore(tmp_path)
    assert seed_demo(store) == len(DEMO)
    assert seed_demo(store) == 0  # only once

    cands = store.list(Candidate)
    assert all(c.is_demo and "(demo)" in c.name and c.email.endswith("@example.com") for c in cands)

    for ev in store.list(Evaluation):
        turns = {
            t.index: Turn(index=t.index, speaker=t.speaker, text=t.text, phase=t.phase)
            for t in store.list(TranscriptTurn, call_id=ev.call_id)
        }
        for cs in store.list(CompetencyScore, evaluation_id=ev.id):
            for e in cs.evidence:
                assert quote_ok(e["quote"], e["turn_index"], turns), (cs.competency_id, e)

    listing = shortlist(store)
    assert listing["needs_review"] and listing["ranked"]
    assert all(r["is_demo"] for r in listing["needs_review"] + listing["ranked"])
    scores = [r["score"] for r in listing["ranked"]]
    assert scores == sorted(scores, reverse=True)
    a = store.list(Application)[0]
    assert candidate_detail(store, a.id)["is_demo"] is True

    monkeypatch.setattr("core.demo.get_settings", lambda: type("S", (), {"data_dir": tmp_path}))
    assert remove_demo(store) == len(DEMO)
    assert store.list(Candidate) == [] and store.list(Evaluation) == []
