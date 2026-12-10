"""Load and validate a role config (roles/<key>.yaml).

A bad config must fail loudly at startup with a message a non-programmer can act on,
for example: "competency_weights must total 100, got 95".
"""

from functools import lru_cache
from pathlib import Path
from typing import Literal

import yaml
from pydantic import Field, ValidationError, model_validator

from core.rubric import ROLES_DIR, ConfigError, Rubric, Strict, format_errors, load_rubric

PHASE_IDS = (1, 2, 3, 4, 5, 6)
HARD_CALL_LIMIT_S = 12 * 60


class Company(Strict):
    name: str
    approved_facts: list[str] = Field(min_length=1)


class Range(Strict):
    min: float = Field(ge=0)
    max: float = Field(ge=0)

    @model_validator(mode="after")
    def ordered(self):
        if self.min > self.max:
            raise ValueError(f"min ({self.min}) must not be larger than max ({self.max})")
        return self


class LogisticsRules(Strict):
    office_city: str
    office_area: str | None = None
    work_mode: Literal["onsite", "hybrid", "remote"]
    office_days_per_week: int = Field(ge=0, le=7)
    ctc_lpa: Range
    notice_period_max_days: int = Field(ge=0)
    joining_within_days: int = Field(ge=0)
    experience_months: Range


class Phase(Strict):
    name: str
    budget_s: int = Field(gt=0)
    targets: list[str] = []


class TechnicalFallback(Strict):
    main: str
    follow_ups: list[str] = Field(min_length=2, max_length=2)


class ScriptQuestion(Strict):
    target: str
    text: str
    draft: bool = False  # new wording that still needs HR review


REQUIRED_LINES = {
    "confirm_logistics", "redirect", "repeat", "silence", "silence_gentle", "long_answer", "is_human",
    "how_did_i_do", "hr_follow_up", "distress", "reschedule_close", "refuse_recording_close",
    "stop_close", "no_response_close", "technical_close", "time_limit_close", "welcome_back",
    "closing",
}  # fmt: skip


class InterviewScript(Strict):
    words_per_second: float = Field(gt=0)
    opening: str
    consent: str
    phase_intros: dict[int, str]
    questions: dict[int, list[ScriptQuestion]]
    lines: dict[str, str]

    @model_validator(mode="after")
    def complete(self):
        missing = REQUIRED_LINES - set(self.lines)
        if missing:
            raise ValueError(f"interview.lines is missing: {', '.join(sorted(missing))}")
        if set(self.phase_intros) != {2, 3, 4, 5, 6}:
            raise ValueError("interview.phase_intros needs exactly phases 2 to 6")
        for phase in (4, 5, 6):
            if not self.questions.get(phase):
                raise ValueError(
                    f"interview.questions needs at least one question for phase {phase}"
                )
        for phase, qs in self.questions.items():
            for q in qs:
                if q.text.count("?") != 1:
                    raise ValueError(
                        f"phase {phase} {q.target}: a question must contain exactly one '?'"
                    )
        return self


class RoleConfig(Strict):
    key: str = Field(pattern=r"^[a-z0-9_]+$")
    title: str
    experience_label: str
    demo_values: bool
    company: Company
    job_description: str
    must_have_skills: list[str] = Field(min_length=1)
    logistics_rules: LogisticsRules
    rubric: Path
    competency_weights: dict[str, int]
    coverage_threshold_pct: int = Field(ge=1, le=100)
    # Equal scores are ordered by these groups in turn (average rating of each group).
    tie_breakers: list[list[str]] = [["C01", "C02"], ["C07"]]
    phases: dict[int, Phase]
    max_follow_ups: dict[int | Literal["default"], int]
    preferred_lean: Literal["impact", "experimental", "balanced"]
    next_round_message: str
    response_time: str
    relevance_keywords: list[str] = Field(min_length=1)
    technical_fallback: TechnicalFallback
    interview: InterviewScript

    @model_validator(mode="after")
    def weights_total_100(self):
        bad = {k: w for k, w in self.competency_weights.items() if w <= 0}
        if bad:
            raise ValueError(f"competency_weights must be positive, got {bad}")
        total = sum(self.competency_weights.values())
        if total != 100:
            parts = ", ".join(f"{k}={w}" for k, w in self.competency_weights.items())
            raise ValueError(f"competency_weights must total 100, got {total} ({parts})")
        return self

    @model_validator(mode="after")
    def six_phases_within_time(self):
        if tuple(sorted(self.phases)) != PHASE_IDS:
            raise ValueError(f"phases must be exactly 1 to 6, got {sorted(self.phases)}")
        total = sum(p.budget_s for p in self.phases.values())
        if total > HARD_CALL_LIMIT_S:
            raise ValueError(
                f"phase budgets total {total}s, over the hard call limit of {HARD_CALL_LIMIT_S}s"
            )
        return self

    @model_validator(mode="after")
    def follow_up_limits(self):
        if "default" not in self.max_follow_ups:
            raise ValueError("max_follow_ups needs a 'default' value")
        if any(v < 0 or v > 2 for v in self.max_follow_ups.values()):
            raise ValueError("max_follow_ups values must be between 0 and 2")
        return self

    def follow_ups_for(self, phase: int) -> int:
        return self.max_follow_ups.get(phase, self.max_follow_ups["default"])

    @property
    def total_budget_s(self) -> int:
        return sum(p.budget_s for p in self.phases.values())


class Role:
    """A validated role config together with its validated rubric."""

    def __init__(self, config: RoleConfig, rubric: Rubric):
        self.config = config
        self.rubric = rubric


def check_against_rubric(config: RoleConfig, rubric: Rubric, path: Path) -> None:
    problems: list[str] = []
    weighted, rubric_ids = set(config.competency_weights), rubric.competency_ids
    if missing := rubric_ids - weighted:
        problems.append(f"competency_weights has no weight for: {', '.join(sorted(missing))}")
    if unknown := weighted - rubric_ids:
        problems.append(
            f"competency_weights names competencies not in the rubric: {', '.join(sorted(unknown))}"
        )
    targeted = {t for p in config.phases.values() for t in p.targets}
    if unknown_targets := targeted - rubric.all_target_ids:
        problems.append(f"phase targets not in the rubric: {', '.join(sorted(unknown_targets))}")
    if never_asked := weighted - targeted:
        problems.append(
            f"these scored competencies are not targeted by any phase, so they could never be "
            f"rated: {', '.join(sorted(never_asked))}"
        )
    if unknown_ties := {c for group in config.tie_breakers for c in group} - rubric_ids:
        problems.append(
            f"tie_breakers names unknown competencies: {', '.join(sorted(unknown_ties))}"
        )
    if problems:
        raise ConfigError(f"{path.name} is invalid:\n" + "\n".join(f"  - {p}" for p in problems))


def load_role_file(path: Path) -> Role:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ConfigError(f"role config not found: {path}") from None
    try:
        config = RoleConfig.model_validate(data)
    except ValidationError as exc:
        raise ConfigError(format_errors(path, exc)) from None
    rubric = load_rubric(
        config.rubric if config.rubric.is_absolute() else path.parent / config.rubric
    )
    check_against_rubric(config, rubric, path)
    return Role(config, rubric)


@lru_cache
def load_role(key: str) -> Role:
    return load_role_file(ROLES_DIR / f"{key}.yaml")


def all_role_keys() -> list[str]:
    return sorted(p.stem for p in ROLES_DIR.glob("*.yaml"))
