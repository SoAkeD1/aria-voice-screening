"""Load and validate a scoring rubric (roles/rubrics/*.yaml)."""

from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

from core.config import REPO_ROOT

ROLES_DIR = REPO_ROOT / "roles"


class ConfigError(ValueError):
    """A role or rubric file is invalid. The message lists every problem in plain words."""


def format_errors(path: Path, exc: ValidationError) -> str:
    lines = [f"{path.name} is invalid:"]
    for err in exc.errors():
        where = ".".join(str(p) for p in err["loc"]) or "(file)"
        msg = err["msg"].removeprefix("Value error, ")
        lines.append(f"  - {where}: {msg}")
    return "\n".join(lines)


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class SubSkill(Strict):
    name: str
    internal_pct: int = Field(gt=0, le=100)
    look_for: str


class Competency(Strict):
    id: str = Field(pattern=r"^C\d{2}$")
    name: str
    sub_skills: list[SubSkill] = Field(min_length=1)
    levels: dict[int, str]
    examples: dict[int, str]

    @field_validator("levels")
    @classmethod
    def all_five_levels(cls, v: dict[int, str]) -> dict[int, str]:
        if set(v) != {1, 2, 3, 4, 5} or not all(s.strip() for s in v.values()):
            raise ValueError("needs a non-empty description for each level 1, 2, 3, 4 and 5")
        return v

    @field_validator("examples")
    @classmethod
    def examples_for_1_3_5(cls, v: dict[int, str]) -> dict[int, str]:
        if not {1, 3, 5} <= set(v) or not all(v[k].strip() for k in (1, 3, 5)):
            raise ValueError("needs example answers for levels 1, 3 and 5")
        return v

    @model_validator(mode="after")
    def sub_skills_total_100(self):
        total = sum(s.internal_pct for s in self.sub_skills)
        if total != 100:
            raise ValueError(f"{self.id} sub-skill percentages must total 100, got {total}")
        return self


class NoteItem(Strict):
    id: str
    name: str
    question: str | None = None
    probe: str | None = None
    record: str | None = None


class Rubric(Strict):
    version: str
    source: str
    scale: dict[int | str, str]
    rules: list[str] = Field(min_length=1)
    competencies: list[Competency] = Field(min_length=1)
    qualitative: list[NoteItem] = []
    logistics: list[NoteItem] = []
    verification: list[NoteItem] = []

    @model_validator(mode="after")
    def unique_ids(self):
        ids = [
            i.id
            for group in (self.competencies, self.qualitative, self.logistics, self.verification)
            for i in group
        ]
        dupes = sorted({i for i in ids if ids.count(i) > 1})
        if dupes:
            raise ValueError(f"ids must be unique, repeated: {', '.join(dupes)}")
        return self

    @property
    def competency_ids(self) -> set[str]:
        return {c.id for c in self.competencies}

    @property
    def all_target_ids(self) -> set[str]:
        return self.competency_ids | {i.id for i in self.qualitative + self.logistics}

    def competency(self, cid: str) -> Competency:
        return next(c for c in self.competencies if c.id == cid)


def load_rubric(path: Path) -> Rubric:
    path = path if path.is_absolute() else ROLES_DIR / path
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ConfigError(f"rubric file not found: {path}") from None
    try:
        return Rubric.model_validate(data)
    except ValidationError as exc:
        raise ConfigError(format_errors(path, exc)) from None
