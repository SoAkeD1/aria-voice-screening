"""HR routes. Every route except /hr/login needs a valid HR session cookie.

Candidates never receive a session, so scores, transcripts and recordings are unreachable for
them, in the browser or by calling the API directly.
"""

from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response
from fastapi.responses import FileResponse, PlainTextResponse
from pydantic import BaseModel

from core.call_links import audio_key, check_audio_key
from core.calls import active_call
from core.config import get_settings
from core.dashboard import ActionError, candidate_detail, decide, override_rating, shortlist, to_csv
from core.hr_auth import SESSION_HOURS, check_login, make_session, parse_users, read_session
from core.models import Actor, Call
from core.privacy import delete_application
from core.status import IllegalTransition
from core.store import NotFound, Store, get_store

COOKIE = "aria_hr"
router = APIRouter(prefix="/hr", tags=["hr"])


def _store() -> Store:
    return get_store()


StoreDep = Annotated[Store, Depends(_store)]


def current_hr(aria_hr: Annotated[str | None, Cookie()] = None) -> str:
    s = get_settings()
    if not s.session_secret or not s.hr_users:
        raise HTTPException(503, detail={"message": "HR login is not configured on this server."})
    email = read_session(s.session_secret, aria_hr) if aria_hr else None
    if email is None or email not in parse_users(s.hr_users):
        raise HTTPException(401, detail={"message": "Please log in."})
    return email


HrDep = Annotated[str, Depends(current_hr)]


class Login(BaseModel):
    email: str
    password: str


@router.post("/login")
def login(body: Login, response: Response) -> dict:
    s = get_settings()
    if not s.session_secret or not s.hr_users:
        raise HTTPException(503, detail={"message": "HR login is not configured on this server."})
    if not check_login(parse_users(s.hr_users), body.email, body.password):
        raise HTTPException(401, detail={"message": "Email or password is wrong."})
    email = body.email.strip().lower()
    secure = s.web_origin.startswith("https://")
    response.set_cookie(
        COOKIE, make_session(s.session_secret, email), max_age=SESSION_HOURS * 3600,
        httponly=True, secure=secure, samesite="none" if secure else "lax", path="/",
    )  # fmt: skip
    return {"email": email}


@router.post("/logout")
def logout(response: Response) -> dict:
    response.delete_cookie(COOKIE, path="/")
    return {"ok": True}


@router.get("/me")
def me(hr: HrDep) -> dict:
    return {"email": hr}


@router.get("/candidates")
def candidates(
    hr: HrDep,
    store: StoreDep,
    role: str | None = None,
    status: str | None = None,
    max_notice_days: int | None = None,
    flag: str | None = None,
) -> dict:
    return shortlist(store, role, status, max_notice_days, flag)


@router.get("/candidates/{application_id}")
def candidate(application_id: str, hr: HrDep, store: StoreDep) -> dict:
    try:
        body = candidate_detail(store, application_id)
    except (NotFound, ValueError):
        raise HTTPException(404, detail={"message": "Candidate not found."}) from None
    call = body.get("call")
    if call and call.get("recording"):
        key = audio_key(get_settings().session_secret, call["id"])
        call["recording_url"] = f"/hr/recordings/{call['id']}?k={key}"
    return body


class Deletion(BaseModel):
    reason: str


@router.post("/candidates/{application_id}/delete")
def delete_candidate(application_id: str, body: Deletion, hr: HrDep, store: StoreDep) -> dict:
    """Remove the resume, audio, transcript, scores and history of this application for good."""
    reason = " ".join(body.reason.split())
    if len(reason) < 3:
        raise HTTPException(422, detail={"message": "Please give a reason for deleting."})
    try:
        if active_call(store, application_id):
            raise HTTPException(
                409, detail={"message": "A call is in progress. Delete it after the call ends."}
            )
        counts = delete_application(
            store,
            get_settings().data_dir,
            application_id,
            actor=Actor.HUMAN,
            actor_name=hr,
            reason=reason,
        )
    except (NotFound, ValueError):
        raise HTTPException(404, detail={"message": "Candidate not found."}) from None
    return {"deleted": counts}


class Decision(BaseModel):
    action: str  # shortlist | not_selected | request_call | mark_reviewed
    reason: str = ""


@router.post("/candidates/{application_id}/decision")
def decision(application_id: str, body: Decision, hr: HrDep, store: StoreDep) -> dict:
    try:
        app = decide(store, application_id, body.action, hr, body.reason)
    except IllegalTransition:
        raise HTTPException(
            409, detail={"message": "That action is not possible from the current status."}
        ) from None
    except ActionError as exc:
        raise HTTPException(422, detail={"message": str(exc)}) from None
    except (NotFound, ValueError):
        raise HTTPException(404, detail={"message": "Candidate not found."}) from None
    return {"status": app.status.value}


class Override(BaseModel):
    rating: int | None
    reason: str


@router.post("/scores/{score_id}")
def change_rating(score_id: str, body: Override, hr: HrDep, store: StoreDep) -> dict:
    try:
        ev = override_rating(store, score_id, body.rating, body.reason, hr)
    except ActionError as exc:
        raise HTTPException(422, detail={"message": str(exc)}) from None
    except (NotFound, ValueError):
        raise HTTPException(404, detail={"message": "Rating not found."}) from None
    return {"final_score": ev.final_score, "coverage_pct": ev.coverage_pct}


@router.get("/recordings/{call_id}")
def recording(
    call_id: str,
    store: StoreDep,
    k: str = "",
    aria_hr: Annotated[str | None, Cookie()] = None,
) -> FileResponse:
    """Needs either the HR login cookie or a 30-minute link from the candidate page."""
    s = get_settings()
    if not (s.session_secret and k and check_audio_key(s.session_secret, call_id, k)):
        current_hr(aria_hr)  # raises 401 / 503
    try:
        call = store.get(Call, call_id)
    except (NotFound, ValueError):
        raise HTTPException(404, detail={"message": "Recording not found."}) from None
    data_dir = Path(get_settings().data_dir).resolve()
    path = (data_dir / (call.recording_file or "")).resolve()
    if not call.recording_file or data_dir not in path.parents or not path.is_file():
        raise HTTPException(404, detail={"message": "Recording not found."})
    # FileResponse answers HTTP range requests, so the audio player can jump to any moment.
    return FileResponse(
        path, media_type="audio/wav", headers={"Cache-Control": "private, no-store"}
    )


@router.get("/export.csv")
def export_csv(hr: HrDep, store: StoreDep, role: str | None = None) -> PlainTextResponse:
    return PlainTextResponse(
        to_csv(shortlist(store, role)),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="aria-shortlist.csv"'},
    )
