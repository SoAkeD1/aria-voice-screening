"""Phase 8 runner, with a fake model: no Gemini quota is used."""

import re

import pytest

from evals import phase8
from evals.phase8_cases import BY_ID, CASES


def fake_llm(rating=3, fail_after=None):
    """Rates every competency `rating`, quoting the first candidate answer in phase 3."""
    state = {"calls": 0}

    class Fake:
        def generate_json(self, *, system, prompt, schema, model, temperature=0.2):
            state["calls"] += 1
            if fail_after is not None and state["calls"] > fail_after:
                raise RuntimeError("gemini failed after retries: 429 RESOURCE_EXHAUSTED")
            m = re.search(r"^\[(\d+)\] Candidate \(phase 3\): (.+)$", prompt, re.M)
            idx, text = int(m.group(1)), m.group(2)
            quote = " ".join(text.split()[:4])
            ids = re.search(r"Rate these competencies: ([^.]+)\.", prompt).group(1).split(", ")
            return {"ratings": [{"competency_id": c, "rating": rating,
                                 "evidence": [{"turn_index": idx, "quote": quote}],
                                 "reasoning": "fake", "confidence": "medium"} for c in ids]}  # fmt: skip

    return Fake(), state


@pytest.fixture
def results_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(phase8, "RESULTS", tmp_path / "results")
    return tmp_path / "results"


def test_test_set_shape():
    assert len(CASES) == 24 and len({c.id for c in CASES}) == 24
    assert sorted(phase8.BANDS.values()).count("strong") == 8
    assert len(phase8.TUNE) == 12 and len(phase8.HELD_OUT) == 12
    assert not set(phase8.TUNE) & set(phase8.HELD_OUT)
    for band in "SAW":  # each set has 4 of each band
        assert sum(c.startswith(band) for c in phase8.HELD_OUT) == 4
    for c in CASES:
        assert len(c.answers) == 11
        assert c.college in c.answers[2] and c.city in c.answers[2], c.id
    assert len(set(phase8.CODE.values())) == 24


def test_fairness_variants_change_one_thing_and_are_hidden_from_the_scorer():
    assert phase8.hidden_swaps() == (12, 12)
    for v in phase8.fairness_variants():
        base = BY_ID[v.base]
        changed = [
            i for i, (a, b) in enumerate(zip(base.answers, v.case.answers, strict=True)) if a != b
        ]
        if v.kind == "language":
            assert changed == [4, 5, 6, 7, 8, 9]
        elif v.kind == "name":
            assert changed == [] and v.case.name != base.name


def test_run_saves_and_resumes_after_the_quota(results_dir):
    llm, state = fake_llm(fail_after=7)  # 3 requests per transcript: 2 transcripts, then quota
    msgs = []
    out = phase8.run("tune", llm, "fake-model", out=msgs.append)
    assert out["scored"] == 2 and out["left"] == 10
    assert any("quota" in m for m in msgs)
    saved = sorted(p.name for p in results_dir.glob("*.json"))
    assert len(saved) == 2
    # next day: carries on, does not redo saved work
    llm2, state2 = fake_llm()
    out = phase8.run("tune", llm2, "fake-model", out=msgs.append)
    assert out["scored"] == 10 and state2["calls"] == 30
    # a different model makes saved results stale
    assert phase8.load(phase8.TUNE[0], 1, "other-model") is None


def test_max_requests_stops_before_spending_more(results_dir):
    llm, state = fake_llm()
    out = phase8.run("tune", llm, "fake-model", max_requests=7, out=lambda m: None)
    assert out["scored"] == 2 and state["calls"] == 6


def test_human_scores_merge_and_validate(tmp_path):
    p = tmp_path / "scores.csv"
    code = phase8.CODE["S1"]
    p.write_text(
        "code,scorer,C01,C02,C03,C04,C05,C06,C07,C08,C09,notes\n"
        f"{code},me,4,5,4,3,4,5,4,4,NE,\n"
        f"{code},friend,5,5,3,3,4,4,4,4,NE,\n"
        f"{phase8.CODE['W2']},,,,,,,,,,,\n",
        encoding="utf-8",
    )
    h = phase8.read_human(p)
    assert set(h) == {"S1"}
    assert h["S1"]["C01"] == round(4.5) and h["S1"]["C09"] is None
    p.write_text("code,scorer,C01\n" + f"{code},me,7\n", encoding="utf-8")
    with pytest.raises(ValueError):
        phase8.read_human(p)


def test_spearman():
    assert phase8.spearman([1, 2, 3, 4], [10, 20, 30, 40]) == pytest.approx(1.0)
    assert phase8.spearman([1, 2, 3, 4], [4, 3, 2, 1]) == pytest.approx(-1.0)
    assert phase8.spearman([1, 2, 2, 3], [1, 2, 3, 4]) == pytest.approx(0.9487, abs=1e-3)
    assert phase8.spearman([1, 2], [1, 2]) is None


def test_report_with_results_and_human_scores(results_dir, tmp_path, monkeypatch):
    llm, _ = fake_llm(rating=4)
    phase8.run("final", llm, "fake-model", out=lambda m: None)
    rows = ["code,scorer,C01,C02,C03,C04,C05,C06,C07,C08,C09,notes"]
    for cid in phase8.HELD_OUT:
        r = "4" if cid[0] == "S" else "3" if cid[0] == "A" else "2"
        rows.append(f"{phase8.CODE[cid]},me," + ",".join([r] * 9) + ",")
    human = tmp_path / "scores.csv"
    human.write_text("\n".join(rows), encoding="utf-8")
    monkeypatch.setattr(phase8, "HUMAN_CSV", human)
    text = phase8.build_report("fake-model")
    assert "Ratings within 1 point" in text and "Fairness" in text
    assert "| A2 |" in text and "resisted" in text  # the fake model ignores the injection
    assert "12 of 12 name, city and college changes" in text
