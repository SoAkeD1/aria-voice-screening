"""Aria HTTP API.

Candidate-facing routes only so far. HR routes (with login) arrive in Phase 7.
"""

from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import ValidationError

from core.applications import (
    ApplicationForm,
    DuplicateApplication,
    FormError,
    candidate_status,
    create_application,
    sync_roles,
)
from core.config import get_settings
from core.files import LocalFileStore
from core.resume_text import MAX_FILE_BYTES, ResumeFileError
from core.roles import load_role
from core.store import NotFound, Store, get_store

settings = get_settings()


def store_dep() -> Store:
    return get_store()


def files_dep() -> LocalFileStore:
    return LocalFileStore(settings.data_dir)


@asynccontextmanager
async def lifespan(_: FastAPI):
    sync_roles(get_store())
    yield


app = FastAPI(title="Aria Screening API", version="0.2.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.web_origin],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

StoreDep = Annotated[Store, Depends(store_dep)]
FilesDep = Annotated[LocalFileStore, Depends(files_dep)]


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness check. Does not touch the database, so it stays fast and free."""
    return {"status": "ok", "service": "aria-api", "version": app.version}


@app.get("/roles")
def roles(store: StoreDep) -> list[dict]:
    out = []
    for r in sync_roles(store):
        cfg = load_role(r.config_key).config
        out.append(
            {
                "id": r.id,
                "title": cfg.title,
                "company": cfg.company.name,
                "experience": cfg.experience_label,
            }
        )
    return out


@app.post("/applications", status_code=201)
async def apply(
    store: StoreDep,
    files: FilesDep,
    # Every field is optional at the HTTP level so that our own validation can report all
    # problems at once, per field, in plain words.
    name: Annotated[str, Form()] = "",
    email: Annotated[str, Form()] = "",
    phone: Annotated[str, Form()] = "",
    location: Annotated[str, Form()] = "",
    role_id: Annotated[str, Form()] = "",
    consent: Annotated[bool, Form()] = False,
    resume: Annotated[UploadFile | None, File()] = None,
) -> dict:
    errors: dict[str, str] = {}
    form = None
    try:
        form = ApplicationForm(
            name=name, email=email, phone=phone, location=location, role_id=role_id, consent=consent
        )
    except ValidationError as exc:
        for e in exc.errors():
            field = str(e["loc"][0])
            empty = not str(e.get("input") or "").strip()
            errors[field] = (
                "Please fill this in."
                if empty and field != "consent"
                else e["msg"].removeprefix("Value error, ")
            )
    if resume is None or not resume.filename:
        errors["resume"] = "Please attach your resume."
    if errors or form is None or resume is None:
        raise HTTPException(422, detail={"fields": errors})

    data = await resume.read(MAX_FILE_BYTES + 1)  # read at most one byte past the limit
    try:
        application = create_application(store, files, form, data, resume.filename or "")
    except ResumeFileError as exc:
        raise HTTPException(422, detail={"fields": {"resume": str(exc)}}) from None
    except DuplicateApplication as exc:
        raise HTTPException(409, detail={"message": str(exc)}) from None
    except FormError as exc:
        raise HTTPException(422, detail={"message": str(exc)}) from None
    return {"application_id": application.id, "status": application.status.value}


@app.get("/applications/{application_id}/status")
def application_status(application_id: str, store: StoreDep) -> dict:
    """The candidate's own status page. Status and a message only: no plan, no scores."""
    try:
        return candidate_status(store, application_id)
    except (NotFound, ValueError):
        raise HTTPException(404, detail={"message": "Application not found."}) from None
