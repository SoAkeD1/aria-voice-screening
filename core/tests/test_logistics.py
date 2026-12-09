import pytest

from core.logistics import LogisticsFacts, evaluate_logistics
from core.models import LogisticsStatus as L
from core.roles import load_role

# Pune, hybrid 3 days, CTC up to 20 LPA, notice up to 30 days (demo values)
RULES = load_role("ai_engineer").config.logistics_rules


def status(cid, **facts):
    return evaluate_logistics(LogisticsFacts(**facts), RULES)[cid].status


def test_nothing_answered_is_not_confirmed_never_not_aligned():
    flags = evaluate_logistics(LogisticsFacts(), RULES)
    for cid in ("H01", "H02", "H03", "H04", "H05", "H06"):
        assert flags[cid].status == L.NOT_CONFIRMED, cid
    assert flags["H07"].status == L.NOT_APPLICABLE


def test_the_sample_call_candidate_is_aligned():
    """Aarav in the problem statement: Pune, hybrid OK, 30 days notice, 18 LPA."""
    flags = evaluate_logistics(
        LogisticsFacts(
            experience_months=24,
            city="pune",
            accepts_office_days="yes",
            expected_ctc_lpa_min=18,
            notice_days=30,
            joining_days=30,
        ),  # fmt: skip
        RULES,
    )
    assert {k: v.status for k, v in flags.items() if k != "H07"} == {
        "H01": L.ALIGNED, "H02": L.ALIGNED, "H03": L.ALIGNED,
        "H04": L.ALIGNED, "H05": L.ALIGNED, "H06": L.ALIGNED,
    }  # fmt: skip
    assert flags["H04"].note == "Expects 18 LPA; within the 20 LPA cap."


@pytest.mark.parametrize(
    "facts,expected",
    [
        ({"expected_ctc_lpa_min": 25}, L.NOT_ALIGNED),
        ({"expected_ctc_lpa_min": 25, "ctc_flexible": True}, L.CONDITIONAL),
        ({"expected_ctc_lpa_min": 18, "expected_ctc_lpa_max": 24}, L.CONDITIONAL),
        ({"expected_ctc_lpa_min": 20}, L.ALIGNED),  # exactly the cap
    ],
)
def test_ctc(facts, expected):
    assert status("H04", **facts) == expected


@pytest.mark.parametrize(
    "facts,expected",
    [
        ({"notice_days": 60}, L.NOT_ALIGNED),
        ({"notice_days": 60, "early_release": "conditional"}, L.CONDITIONAL),
        ({"notice_days": 60, "early_release": "yes"}, L.ALIGNED),
        ({"notice_days": 0}, L.ALIGNED),
    ],
)
def test_notice(facts, expected):
    assert status("H05", **facts) == expected


@pytest.mark.parametrize(
    "facts,expected",
    [
        ({"city": "Bengaluru"}, L.NOT_CONFIRMED),  # relocation not asked yet
        ({"city": "Bengaluru", "relocation": "yes"}, L.ALIGNED),
        ({"city": "Bengaluru", "relocation": "conditional"}, L.CONDITIONAL),
        ({"city": "Bengaluru", "relocation": "no"}, L.NOT_ALIGNED),
        ({"city": "  PUNE "}, L.ALIGNED),
    ],
)
def test_location(facts, expected):
    assert status("H02", **facts) == expected


@pytest.mark.parametrize(
    "months,expected", [(6, L.NOT_ALIGNED), (12, L.ALIGNED), (36, L.ALIGNED), (60, L.CONDITIONAL)]
)
def test_experience(months, expected):
    assert status("H01", experience_months=months) == expected


def test_office_days_and_joining():
    assert status("H03", accepts_office_days="no") == L.NOT_ALIGNED
    assert status("H03", accepts_office_days="conditional") == L.CONDITIONAL
    assert status("H06", joining_days=90) == L.NOT_ALIGNED


def test_remote_role_marks_location_and_office_days_not_applicable():
    remote = RULES.model_copy(update={"work_mode": "remote"})
    flags = evaluate_logistics(LogisticsFacts(city="Delhi"), remote)
    assert flags["H02"].status == flags["H03"].status == L.NOT_APPLICABLE
