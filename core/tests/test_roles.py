"""Role config and rubric validation: a bad file must fail with a clear message."""

import copy
from pathlib import Path

import pytest
import yaml

from core.roles import all_role_keys, load_role, load_role_file
from core.rubric import ROLES_DIR, ConfigError

GOOD = yaml.safe_load((ROLES_DIR / "ai_engineer.yaml").read_text(encoding="utf-8"))
RUBRIC = yaml.safe_load((ROLES_DIR / "rubrics" / "ai_engineer_v1.yaml").read_text(encoding="utf-8"))


def write_role(tmp_path: Path, data: dict, rubric: dict | None = None) -> Path:
    (tmp_path / "rubrics").mkdir(exist_ok=True)
    (tmp_path / "rubrics" / "ai_engineer_v1.yaml").write_text(
        yaml.safe_dump(rubric or RUBRIC), encoding="utf-8"
    )
    path = tmp_path / "test_role.yaml"
    path.write_text(yaml.safe_dump(data), encoding="utf-8")
    return path


def load_modified(tmp_path, change=None, rubric_change=None):
    data, rubric = copy.deepcopy(GOOD), copy.deepcopy(RUBRIC)
    if change:
        change(data)
    if rubric_change:
        rubric_change(rubric)
    return load_role_file(write_role(tmp_path, data, rubric))


def test_every_shipped_role_is_valid():
    assert all_role_keys() == ["ai_engineer"]
    for key in all_role_keys():
        role = load_role(key)
        assert sum(role.config.competency_weights.values()) == 100


def test_unchanged_copy_loads(tmp_path):
    assert load_modified(tmp_path).config.title == "AI Engineer"


def test_weights_not_totalling_100_fail_clearly(tmp_path):
    def lower(d):
        d["competency_weights"]["C01"] = 10

    with pytest.raises(ConfigError, match=r"competency_weights must total 100, got 95"):
        load_modified(tmp_path, lower)


def test_zero_or_negative_weight_fails(tmp_path):
    def zero(d):
        d["competency_weights"]["C08"] = 0
        d["competency_weights"]["C09"] = 10

    with pytest.raises(ConfigError, match="must be positive"):
        load_modified(tmp_path, zero)


def test_weight_for_unknown_competency_fails(tmp_path):
    def rename(d):
        d["competency_weights"]["C99"] = d["competency_weights"].pop("C09")

    with pytest.raises(ConfigError) as err:
        load_modified(tmp_path, rename)
    assert "not in the rubric: C99" in str(err.value)
    assert "no weight for: C09" in str(err.value)


def test_scored_competency_never_asked_fails(tmp_path):
    def drop(d):
        d["phases"][5]["targets"] = ["P04"]  # C09 is no longer asked anywhere

    with pytest.raises(ConfigError, match="could never be rated: C09"):
        load_modified(tmp_path, drop)


def test_missing_phase_fails(tmp_path):
    with pytest.raises(ConfigError, match="phases must be exactly 1 to 6"):
        load_modified(tmp_path, lambda d: d["phases"].pop(6))


def test_budget_over_hard_limit_fails(tmp_path):
    def long(d):
        d["phases"][3]["budget_s"] = 600

    with pytest.raises(ConfigError, match="over the hard call limit of 720s"):
        load_modified(tmp_path, long)


def test_ctc_range_backwards_fails(tmp_path):
    def flip(d):
        d["logistics_rules"]["ctc_lpa"] = {"min": 30, "max": 10}

    with pytest.raises(ConfigError, match=r"logistics_rules\.ctc_lpa: .*must not be larger"):
        load_modified(tmp_path, flip)


def test_typo_in_field_name_fails(tmp_path):
    def typo(d):
        d["prefered_lean"] = d.pop("preferred_lean")

    with pytest.raises(ConfigError, match="prefered_lean"):
        load_modified(tmp_path, typo)


def test_invalid_lean_fails(tmp_path):
    with pytest.raises(ConfigError, match="preferred_lean"):
        load_modified(tmp_path, lambda d: d.update(preferred_lean="vibes"))


def test_too_many_follow_ups_fails(tmp_path):
    with pytest.raises(ConfigError, match="between 0 and 2"):
        load_modified(tmp_path, lambda d: d["max_follow_ups"].update({3: 5}))


def test_follow_up_limits_match_the_brief():
    role = load_role("ai_engineer").config
    assert role.follow_ups_for(3) == 2
    assert all(role.follow_ups_for(p) == 1 for p in (1, 2, 4, 5, 6))


# --------------------------------------------------------------------------- rubric


def test_rubric_level_missing_fails(tmp_path):
    def drop(r):
        del r["competencies"][0]["levels"][4]

    with pytest.raises(ConfigError, match="each level 1, 2, 3, 4 and 5"):
        load_modified(tmp_path, rubric_change=drop)


def test_rubric_example_missing_fails(tmp_path):
    def drop(r):
        del r["competencies"][2]["examples"][3]

    with pytest.raises(ConfigError, match="example answers for levels 1, 3 and 5"):
        load_modified(tmp_path, rubric_change=drop)


def test_rubric_sub_skills_not_100_fails(tmp_path):
    def change(r):
        r["competencies"][0]["sub_skills"][0]["internal_pct"] = 40

    with pytest.raises(ConfigError, match="C01 sub-skill percentages must total 100, got 105"):
        load_modified(tmp_path, rubric_change=change)


def test_rubric_duplicate_id_fails(tmp_path):
    def dup(r):
        r["competencies"][1]["id"] = "C01"

    with pytest.raises(ConfigError, match="repeated: C01"):
        load_modified(tmp_path, rubric_change=dup)


def test_rubric_matches_hr_doc_weights_and_sub_skills():
    """Weights and sub-skill splits copied from the HR criteria doc, section B."""
    role = load_role("ai_engineer")
    assert role.config.competency_weights == {
        "C01": 15, "C02": 15, "C03": 10, "C04": 15, "C05": 10,
        "C06": 15, "C07": 10, "C08": 5, "C09": 5,
    }  # fmt: skip
    splits = {c.id: [s.internal_pct for s in c.sub_skills] for c in role.rubric.competencies}
    assert splits == {
        "C01": [35, 35, 30], "C02": [30, 35, 35], "C03": [35, 45, 20],
        "C04": [35, 35, 30], "C05": [40, 35, 25], "C06": [30, 35, 35],
        "C07": [40, 35, 25], "C08": [50, 50], "C09": [40, 30, 30],
    }  # fmt: skip


def test_rubric_review_doc_is_up_to_date():
    """docs/rubric_<key>.md must match the YAML. Fix: uv run python scripts/render_rubric.py"""
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "render_rubric", ROLES_DIR.parent / "scripts" / "render_rubric.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for key in all_role_keys():
        doc = ROLES_DIR.parent / "docs" / f"rubric_{key}.md"
        assert doc.read_text(encoding="utf-8") == module.render(key), f"regenerate {doc.name}"


def test_approved_phase_budgets():
    """Approved in the rubric review on 2026-12-09: Phase 3 widened to 170 s, total 480 s."""
    role = load_role("ai_engineer").config
    assert {n: p.budget_s for n, p in role.phases.items()} == {
        1: 45, 2: 65, 3: 170, 4: 65, 5: 70, 6: 65,
    }  # fmt: skip
    assert role.total_budget_s == 480
