"""Typed records: the "tables" of the data model.

Each class is one collection in the store. The JSON store keeps one file per record; a Postgres
store (later) maps each class to one table. Code outside `core/store/` only uses these classes,
never files or SQL.
"""

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any, ClassVar, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field

# Bump when a record's shape changes, and add a step in core/store/migrations.py.
SCHEMA_VERSION = 1


def new_id() -> str:
    return uuid4().hex


def now() -> datetime:
    return datetime.now(UTC)


class Record(BaseModel):
    """Fields every record has."""

    model_config = ConfigDict(extra="forbid", validate_assignment=True)
    collection: ClassVar[str]

    id: str = Field(default_factory=new_id)
    created_at: datetime = Field(default_factory=now)
    updated_at: datetime = Field(default_factory=now)
    schema_version: int = SCHEMA_VERSION


# --------------------------------------------------------------------------- statuses


class ApplicationStatus(StrEnum):
    # main flow
    APPLIED = "applied"
    PREPARING = "preparing"
    READY = "ready"
    IN_CALL = "in_call"
    SCORING = "scoring"
    SCORED = "scored"
    SHORTLISTED = "shortlisted"  # human only
    NOT_SELECTED = "not_selected"  # human only
    # side states
    RESCHEDULED = "rescheduled"
    DECLINED = "declined"
    INCOMPLETE = "incomplete"
    NEEDS_REVIEW = "needs_review"
    FAILED = "failed"


class Actor(StrEnum):
    SYSTEM = "system"  # code: API, job worker, voice agent
    HUMAN = "human"  # a logged-in HR user


class LogisticsStatus(StrEnum):
    """From the HR criteria doc, section F. Logistics are flagged, never scored."""

    ALIGNED = "aligned"
    NOT_ALIGNED = "not_aligned"
    CONDITIONAL = "conditional"
    NOT_CONFIRMED = "not_confirmed"
    NOT_APPLICABLE = "not_applicable"


class VerificationStatus(StrEnum):
    """Resume claim status, from the HR criteria doc, item V05."""

    RESUME_REPORTED = "resume_reported"
    VERBALLY_CONFIRMED = "verbally_confirmed"
    CLARIFIED = "clarified"
    UNRESOLVED = "unresolved"
    INDEPENDENTLY_VERIFIED = "independently_verified"
    UNAVAILABLE = "unavailable"


class JobStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"


# --------------------------------------------------------------------------- records


class Role(Record):
    """A role that is open for applications. Its details live in roles/<config_key>.yaml."""

    collection: ClassVar[str] = "roles"
    config_key: str  # e.g. "ai_engineer"
    title: str
    is_open: bool = True


class Candidate(Record):
    collection: ClassVar[str] = "candidates"
    name: str
    email: str
    phone: str
    location: str
    is_demo: bool = False  # demo data is always labelled


class Application(Record):
    collection: ClassVar[str] = "applications"
    candidate_id: str
    role_id: str
    status: ApplicationStatus = ApplicationStatus.APPLIED
    ai_screening_consent_at: datetime | None = None  # ticked on the form
    resume_file: str | None = None  # path in file storage
    resume_text: str | None = None
    resume_hidden_text: list[str] = []  # hidden text found in the file; never sent to an LLM
    status_reason: str | None = None  # why it is in a side state, in plain words


class QuestionPlan(Record):
    collection: ClassVar[str] = "question_plans"
    application_id: str
    plan: dict[str, Any]  # shape is defined in Phase 2
    model: str
    prompt_version: str


class Call(Record):
    collection: ClassVar[str] = "calls"
    application_id: str
    channel: Literal["browser", "phone", "text"] = "browser"
    started_at: datetime | None = None
    ended_at: datetime | None = None
    recording_consent_at: datetime | None = None  # spoken yes; recording starts only after this
    recording_file: str | None = None
    # Milliseconds from call start to the first sample of the recording, so a transcript turn's
    # started_ms maps to a point in the audio (quote-to-audio).
    recording_offset_ms: int | None = None
    room: str | None = None  # LiveKit room; a rejoin within the time limit goes back into it
    heartbeat_at: datetime | None = None  # the voice worker updates this while the call is live
    end_reason: str | None = (
        None  # completed | rescheduled | declined_recording | stopped | no_response |
        # technical_error | time_limit | abandoned
    )
    current_phase: int = 1
    collected_facts: dict = {}  # logistics facts the candidate stated
    flags: list[str] = []  # e.g. non_english, manipulation_attempt, distressed, llm_error
    asked_targets: list[str] = []  # rubric and logistics ids that were asked about


class TranscriptTurn(Record):
    collection: ClassVar[str] = "transcript_turns"
    call_id: str
    index: int  # order within the call; quotes cite this
    speaker: Literal["agent", "candidate"]
    text: str
    phase: int = Field(ge=1, le=6)
    started_ms: int | None = None  # offset from call start, for quote-to-audio
    ended_ms: int | None = None


class Evaluation(Record):
    collection: ClassVar[str] = "evaluations"
    application_id: str
    call_id: str
    final_score: float | None = None  # None when coverage is below the threshold
    coverage_pct: float = 0.0  # share of total weight that was rated
    needs_review: bool = False
    review_reasons: list[str] = []
    logistics: dict[str, LogisticsStatus] = {}  # criterion id -> status, e.g. "H04"
    summary: dict[str, Any] = {}
    model: str
    prompt_version: str
    rubric_version: str


class CompetencyScore(Record):
    collection: ClassVar[str] = "competency_scores"
    evaluation_id: str
    competency_id: str  # e.g. "C02"
    rating: int | None = Field(default=None, ge=1, le=5)  # None = Not evaluated
    evidence: list[dict[str, Any]] = []  # [{"turn_index": 7, "quote": "..."}]
    reasoning: str = ""
    confidence: Literal["low", "medium", "high"] = "low"
    missing_information: str = ""
    overridden_by_human: bool = False
    override_reason: str | None = None


class Job(Record):
    collection: ClassVar[str] = "jobs"
    kind: str  # e.g. "prepare_plan", "score_call"
    payload: dict[str, Any] = {}
    status: JobStatus = JobStatus.QUEUED
    attempts: int = 0
    max_attempts: int = 3
    run_after: datetime = Field(default_factory=now)  # retry with a delay
    idempotency_key: str | None = None  # the same key is never queued twice
    last_error: str | None = None


class AuditLogEntry(Record):
    collection: ClassVar[str] = "audit_log"
    actor: Actor
    actor_name: str  # "job-worker", "voice-agent", or the HR user's email
    action: str  # e.g. "status_change", "rating_override"
    entity: str  # collection name
    entity_id: str
    details: dict[str, Any] = {}


ALL_RECORDS: tuple[type[Record], ...] = (
    Role,
    Candidate,
    Application,
    QuestionPlan,
    Call,
    TranscriptTurn,
    Evaluation,
    CompetencyScore,
    Job,
    AuditLogEntry,
)
