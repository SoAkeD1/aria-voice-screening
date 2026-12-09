"""Applying for a role, and preparing the interview plan.

`create_application` runs inside the web request: it validates the form and the file right
away, so a candidate with an unreadable resume is asked for another file immediately.
`prepare_plan` runs in the background job worker: resume facts, then the question plan.
"""

import re

from pydantic import BaseModel, Field, field_validator

from core.files import LocalFileStore
from core.llm import LLM
from core.models import Actor, Application, ApplicationStatus, Candidate, QuestionPlan, Role, now
from core.question_plan import build_plan
from core.resume_extract import extract_facts
from core.resume_text import ResumeText, extract
from core.roles import all_role_keys, load_role
from core.status import transition
from core.store.base import Store

PREPARE_JOB = "prepare_plan"
ACTIVE = {
    ApplicationStatus.APPLIED,
    ApplicationStatus.PREPARING,
    ApplicationStatus.READY,
    ApplicationStatus.IN_CALL,
    ApplicationStatus.RESCHEDULED,
}


class FormError(ValueError):
    """A problem with the application the candidate can fix. Safe to show to them."""


class DuplicateApplication(FormError):
    pass


class ApplicationForm(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: str = Field(max_length=200)
    phone: str
    location: str = Field(min_length=2, max_length=100)
    role_id: str
    consent: bool

    @field_validator("name", "location")
    @classmethod
    def strip(cls, v: str) -> str:
        v = " ".join(v.split())
        if len(v) < 2:
            raise ValueError("is too short")
        return v

    @field_validator("email")
    @classmethod
    def email_shape(cls, v: str) -> str:
        v = v.strip().lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[a-z]{2,}", v):
            raise ValueError("is not a valid email address")
        return v

    @field_validator("phone")
    @classmethod
    def phone_digits(cls, v: str) -> str:
        digits = re.sub(r"[\s()+-]", "", v)
        if not digits.isdigit() or not 10 <= len(digits) <= 15:
            raise ValueError("should be 10 to 15 digits")
        return v.strip()

    @field_validator("consent")
    @classmethod
    def must_consent(cls, v: bool) -> bool:
        if not v:
            raise ValueError("is required: please agree to the AI screening to continue")
        return v


def sync_roles(store: Store) -> list[Role]:
    """Make sure every roles/*.yaml has a Role record. Safe to run on every start."""
    existing = {r.config_key: r for r in store.list(Role)}
    for key in all_role_keys():
        if key not in existing:
            existing[key] = store.insert(Role(config_key=key, title=load_role(key).config.title))
    return [r for r in existing.values() if r.is_open]


def create_application(
    store: Store, files: LocalFileStore, form: ApplicationForm, data: bytes, filename: str
) -> Application:
    role = next((r for r in store.list(Role, is_open=True) if r.id == form.role_id), None)
    if role is None:
        raise FormError("This role is not open for applications.")

    resume: ResumeText = extract(data, filename)  # raises ResumeFileError with a friendly message

    with store.lock(f"apply-{form.email}"):
        for c in store.list(Candidate, email=form.email):
            for app in store.list(Application, candidate_id=c.id, role_id=role.id):
                if app.status in ACTIVE:
                    raise DuplicateApplication(
                        "You already have an application in progress for this role."
                    )
        candidate = store.insert(
            Candidate(name=form.name, email=form.email, phone=form.phone, location=form.location)
        )
        app = store.insert(
            Application(
                candidate_id=candidate.id,
                role_id=role.id,
                ai_screening_consent_at=now(),
                resume_file=files.save("resumes", data, resume.kind),
                resume_text=resume.text,
                resume_hidden_text=resume.hidden_text,
            )
        )
    store.enqueue_job(PREPARE_JOB, {"application_id": app.id}, idempotency_key=f"prepare:{app.id}")
    return app


def prepare_plan(store: Store, application_id: str, llm: LLM, model: str) -> QuestionPlan:
    """Background job. Safe to run twice: an existing plan is reused."""
    app = store.get(Application, application_id)
    existing = store.list(QuestionPlan, application_id=app.id)
    if app.status == ApplicationStatus.APPLIED:
        transition(
            store, app.id, ApplicationStatus.PREPARING, actor=Actor.SYSTEM, actor_name="job-worker"
        )
    if existing:
        plan = existing[0]
    else:
        role = load_role(store.get(Role, app.role_id).config_key).config
        candidate = store.get(Candidate, app.candidate_id)
        resume = ResumeText(
            kind="stored", text=app.resume_text or "", hidden_text=app.resume_hidden_text
        )
        facts = extract_facts(resume, llm, model)
        content = build_plan(facts, resume.text, role, candidate.location, llm, model)
        plan = store.insert(
            QuestionPlan(
                application_id=app.id,
                plan=content.model_dump(mode="json")
                | {
                    "facts": facts.facts.model_dump(mode="json"),
                    "dropped": [d.model_dump() for d in facts.dropped],
                },
                model=model,
                prompt_version=f"{content.prompt_versions['extract']}+{content.prompt_versions['plan']}",
            )
        )
    if store.get(Application, app.id).status == ApplicationStatus.PREPARING:
        transition(
            store, app.id, ApplicationStatus.READY, actor=Actor.SYSTEM, actor_name="job-worker"
        )
    return plan


CANDIDATE_MESSAGES = {
    ApplicationStatus.APPLIED: "We have your application.",
    ApplicationStatus.PREPARING: "Aria is reading your resume and preparing your interview.",
    ApplicationStatus.READY: "Your interview is ready.",
    ApplicationStatus.FAILED: "Something went wrong while preparing your interview. Our team has been notified and will contact you.",
}


def candidate_status(store: Store, application_id: str) -> dict[str, str]:
    """What a candidate may see about their own application: the status only. Never scores."""
    app = store.get(Application, application_id)
    shown = app.status if app.status in CANDIDATE_MESSAGES else ApplicationStatus.APPLIED
    if app.status in {
        ApplicationStatus.SCORING,
        ApplicationStatus.SCORED,
        ApplicationStatus.NEEDS_REVIEW,
        ApplicationStatus.SHORTLISTED,
        ApplicationStatus.NOT_SELECTED,
    }:
        return {
            "status": "completed",
            "message": "Thank you. The hiring team reviews every interview.",
        }
    return {"status": shown.value, "message": CANDIDATE_MESSAGES[shown]}
