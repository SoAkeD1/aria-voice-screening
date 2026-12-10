"""Aria HTTP API.

Candidate routes (apply, status, join the screening call) live here; HR routes, all behind a
login, are in api/hr.py under /hr.
"""

from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import ValidationError

from api.channels import BrowserChannel
from api.hr import router as hr_router
from api.limits import RateLimiter, check_daily_budget, client_address
from core.applications import (
    ApplicationForm,
    DuplicateApplication,
    FormError,
    candidate_status,
    create_application,
    sync_roles,
)
from core.call_links import check_key, link_key
from core.calls import active_call
from core.config import get_settings
from core.files import LocalFileStore
from core.models import Application, ApplicationStatus, QuestionPlan
from core.resume_text import MAX_FILE_BYTES, ResumeFileError
from core.roles import load_role
from core.store import NotFound, Store, get_store

settings = get_settings()
apply_limiter = RateLimiter(settings.apply_rate_per_hour)
call_limiter = RateLimiter(settings.call_rate_per_hour)


def store_dep() -> Store:
    return get_store()


def files_dep() -> LocalFileStore:
    return LocalFileStore(settings.data_dir)


@asynccontextmanager
async def lifespan(_: FastAPI):
    store = get_store()
    sync_roles(store)
    if settings.demo_mode:
        from core.demo import seed_demo

        seed_demo(store)
    yield


app = FastAPI(title="Aria Screening API", version="0.2.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.web_origin],
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
    allow_credentials=True,  # the HR session cookie; only our own web origin is allowed
)
app.include_router(hr_router)

StoreDep = Annotated[Store, Depends(store_dep)]
FilesDep = Annotated[LocalFileStore, Depends(files_dep)]


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness check. Does not touch the database, so it stays fast and free."""
    return {"status": "ok", "service": "aria-api", "version": app.version}


@app.get("/privacy")
def privacy() -> dict:
    """The numbers the public privacy notice shows, so it always matches the server's settings."""
    return {"retention_days": settings.retention_days, "contact": settings.privacy_contact}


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
    request: Request,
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
    apply_limiter.check(client_address(request, settings))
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
        body = candidate_status(store, application_id)
        application = store.get(Application, application_id)
    except (NotFound, ValueError):
        raise HTTPException(404, detail={"message": "Application not found."}) from None
    callable_now = application.status in CALLABLE or active_call(store, application.id)
    if callable_now and settings.livekit_api_secret:
        key = link_key(settings.livekit_api_secret, application.id, application.created_at)
        body["call_link"] = f"/call/{application.id}?k={key}"
    return body


# Statuses from which the candidate may start (or restart) the screening call.
CALLABLE = {ApplicationStatus.READY, ApplicationStatus.RESCHEDULED, ApplicationStatus.INCOMPLETE}


@app.post("/applications/{application_id}/call")
def start_call(application_id: str, request: Request, store: StoreDep, k: str = "") -> dict:
    """Join the screening call from the private link (`k`). Returns a short-lived LiveKit token.
    If a call is already in progress (refresh, dropped connection), the candidate goes back into
    the same room and Aria carries on from where she was: one active call per application."""
    call_limiter.check(client_address(request, settings))
    try:
        application = store.get(Application, application_id)
    except (NotFound, ValueError):
        raise HTTPException(404, detail={"message": "Application not found."}) from None
    try:
        check = check_key(settings.livekit_api_secret, application.id, k)
    except ValueError:
        raise HTTPException(
            503, detail={"message": "Calls are not configured on this server."}
        ) from None
    if check == "expired":
        raise HTTPException(
            410, detail={"message": "This call link has expired. The hiring team will contact you."}
        )
    if check != "ok":
        raise HTTPException(403, detail={"message": "This call link is not valid."})
    try:
        channel = BrowserChannel(settings)
    except RuntimeError:
        raise HTTPException(
            503, detail={"message": "Calls are not configured on this server."}
        ) from None

    live = active_call(store, application.id)
    if live and live.room:
        return channel.join(application.id, room=live.room) | {"rejoin": True}
    if application.status not in CALLABLE:
        raise HTTPException(
            409, detail={"message": "This screening call is not available right now."}
        )
    if not store.list(QuestionPlan, application_id=application.id):
        raise HTTPException(409, detail={"message": "Your interview is still being prepared."})
    check_daily_budget(store, settings)  # rejoining a live call above is never blocked
    return channel.join(application.id) | {"rejoin": False}
