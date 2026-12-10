"""Phase 7: HR routes. Nothing about scores is reachable without an HR login."""

import csv
import io
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from fastapi.testclient import TestClient

from api import hr, worker
from api.main import app
from core import evaluate
from core.config import get_settings
from core.hr_auth import hash_password, make_session, read_session
from core.models import (
    Application,
    ApplicationStatus,
    AuditLogEntry,
    Call,
    Candidate,
    CompetencyScore,
    Evaluation,
    Role,
    TranscriptTurn,
    now,
)
from core.store import JsonStore

SECRET = "k" * 40
PASSWORD = "correct horse battery"


@pytest.fixture
def env(tmp_path, monkeypatch):
    store = JsonStore(tmp_path)
    fake = get_settings().model_copy(
        update={"session_secret": SECRET, "hr_users": f"hr@example.com={hash_password(PASSWORD)}",
                "data_dir": str(tmp_path), "webhook_url": ""}
    )  # fmt: skip
    monkeypatch.setattr(hr, "get_settings", lambda: fake)
    monkeypatch.setattr(evaluate, "get_settings", lambda: fake)
    app.dependency_overrides[hr._store] = lambda: store
    yield TestClient(app), store, fake
    app.dependency_overrides.clear()


def add_scored(store, name, score, ratings, status=ApplicationStatus.SCORED, notice=30, review=()):
    role = store.list(Role) or [store.insert(Role(config_key="ai_engineer", title="AI Engineer"))]
    cand = store.insert(
        Candidate(name=name, email=f"{name}@x.com", phone="9876543210", location="Pune")
    )
    a = store.insert(Application(candidate_id=cand.id, role_id=role[0].id, status=status))
    call = store.insert(Call(application_id=a.id, started_at=now(), ended_at=now(),
                             collected_facts={"notice_days": notice},
                             recording_file="recordings/r1.wav"))  # fmt: skip
    store.insert(
        TranscriptTurn(
            call_id=call.id, index=0, speaker="candidate", text="hello there friend", phase=3
        )
    )
    ev = store.insert(Evaluation(
        application_id=a.id, call_id=call.id, final_score=score, coverage_pct=100.0,
        needs_review=status == ApplicationStatus.NEEDS_REVIEW, review_reasons=list(review),
        summary={"strengths": [{"text": f"{name} strength", "turn_indices": [0]}],
                 "concerns": [], "logistics": {"H05": {"status": "aligned" if notice <= 30 else "not_aligned", "note": ""}}},
        model="m", prompt_version="p", rubric_version="ai_engineer_v1",
    ))  # fmt: skip
    for cid, r in ratings.items():
        store.insert(CompetencyScore(evaluation_id=ev.id, competency_id=cid, rating=r))
    return a


def login(client):
    res = client.post("/hr/login", json={"email": "HR@example.com", "password": PASSWORD})
    assert res.status_code == 200, res.text
    return client


ALL = dict.fromkeys(["C01", "C02", "C03", "C04", "C05", "C06", "C07", "C08", "C09"], 3)


def test_nothing_without_login(env):
    client, store, _ = env
    a = add_scored(store, "Asha", 50.0, ALL)
    call = store.list(Call, application_id=a.id)[0]
    sc = store.list(CompetencyScore)[0]
    for method, path in [
        ("get", "/hr/me"), ("get", "/hr/candidates"), ("get", f"/hr/candidates/{a.id}"),
        ("get", f"/hr/recordings/{call.id}"), ("get", "/hr/export.csv"),
        ("post", f"/hr/candidates/{a.id}/decision"), ("post", f"/hr/scores/{sc.id}"),
    ]:  # fmt: skip
        body = {"action": "shortlist", "rating": 5, "reason": "x"}
        res = client.get(path) if method == "get" else client.post(path, json=body)
        assert res.status_code == 401, (path, res.status_code)
    # a forged or expired cookie does not work either
    client.cookies.set(hr.COOKIE, make_session("x" * 40, "hr@example.com"))
    assert client.get("/hr/candidates").status_code == 401
    client.cookies.set(hr.COOKIE, make_session(SECRET, "hr@example.com", now=0))
    assert client.get("/hr/candidates").status_code == 401
    # a valid token for someone who is no longer in HR_USERS
    client.cookies.set(hr.COOKIE, make_session(SECRET, "former@example.com"))
    assert client.get("/hr/candidates").status_code == 401
    # the candidate's own status endpoint never shows a score
    body = client.get(f"/applications/{a.id}/status").json()
    assert "score" not in json.dumps(body).lower() or body["status"] == "completed"
    assert "50" not in json.dumps(body)


def test_wrong_password_and_session_cookie(env):
    client, _, _ = env
    assert (
        client.post("/hr/login", json={"email": "hr@example.com", "password": "nope"}).status_code
        == 401
    )
    assert (
        client.post(
            "/hr/login", json={"email": "who@example.com", "password": PASSWORD}
        ).status_code
        == 401
    )
    res = client.post("/hr/login", json={"email": "hr@example.com", "password": PASSWORD})
    cookie = res.headers["set-cookie"]
    assert (
        "HttpOnly" in cookie
        and '"' not in cookie
        and read_session(SECRET, client.cookies[hr.COOKIE]) == "hr@example.com"
    )
    assert client.get("/hr/me").json() == {"email": "hr@example.com"}
    client.post("/hr/logout")
    assert client.get("/hr/me").status_code == 401


def test_ranking_review_section_ties_and_filters(env):
    client, store, _ = env
    add_scored(store, "Low", 40.0, ALL)
    add_scored(store, "TieOwner", 60.0, ALL | {"C01": 3, "C02": 3, "C07": 5})
    add_scored(store, "TieDeep", 60.0, ALL | {"C01": 4, "C02": 4, "C07": 2})
    add_scored(store, "Late", 90.0, ALL, notice=90)  # logistics mismatch: still ranked first
    add_scored(
        store, "Check", 70.0, ALL, status=ApplicationStatus.NEEDS_REVIEW, review=["C02: disagree"]
    )
    login(client)
    body = client.get("/hr/candidates").json()
    assert [r["name"] for r in body["ranked"]] == ["Late", "TieDeep", "TieOwner", "Low"]
    assert [r["rank"] for r in body["ranked"]] == [1, 2, 3, 4]
    assert body["ranked"][0]["flags"] == ["H05"]
    assert [r["name"] for r in body["needs_review"]] == ["Check"]
    assert body["ranked"][1]["top_strength"] == "TieDeep strength"
    names = lambda q: [r["name"] for r in client.get(f"/hr/candidates?{q}").json()["ranked"]]  # noqa: E731
    assert "Late" not in names("max_notice_days=30")
    assert names("flag=H05") == ["Late"]
    assert "Late" not in names("flag=none")
    assert names("status=scored") == ["Late", "TieDeep", "TieOwner", "Low"]


def test_decisions_need_reasons_and_are_logged(env):
    client, store, _ = env
    a = add_scored(store, "Asha", 50.0, ALL)
    login(client)
    url = f"/hr/candidates/{a.id}/decision"
    assert client.post(url, json={"action": "not_selected"}).status_code == 422  # no reason
    assert client.post(url, json={"action": "fly"}).status_code == 422
    assert client.post(url, json={"action": "shortlist"}).json() == {"status": "shortlisted"}
    assert client.post(url, json={"action": "request_call", "reason": "x"}).status_code == 409
    log = [e for e in store.list(AuditLogEntry, entity_id=a.id) if e.actor_name == "hr@example.com"]
    assert log and log[-1].details["to"] == "shortlisted"


def test_rating_change_needs_a_reason_recalculates_and_logs(env):
    client, store, _ = env
    a = add_scored(store, "Asha", 50.0, ALL)  # all 3s -> 50
    login(client)
    c01 = next(s for s in store.list(CompetencyScore) if s.competency_id == "C01")
    assert client.post(f"/hr/scores/{c01.id}", json={"rating": 5, "reason": " "}).status_code == 422
    assert client.post(f"/hr/scores/{c01.id}", json={"rating": 7, "reason": "x"}).status_code == 422
    res = client.post(
        f"/hr/scores/{c01.id}", json={"rating": 5, "reason": "Explained the async design in turn 9"}
    )
    # by hand: C01 weight 15 at 100 = 1500, the other 85 at 50 = 4250 -> 5750 / 100 = 57.5
    assert res.json() == {"final_score": 57.5, "coverage_pct": 100.0}
    saved = store.get(CompetencyScore, c01.id)
    assert saved.overridden_by_human and saved.override_reason.startswith("Explained")
    entry = next(
        e for e in store.list(AuditLogEntry, entity_id=a.id) if e.action == "rating_override"
    )
    assert (
        entry.details["from"] == 3
        and entry.details["to"] == 5
        and entry.details["score_to"] == 57.5
    )


def test_candidate_page_and_recording(env):
    client, store, fake = env
    a = add_scored(store, "Asha", 50.0, ALL)
    login(client)
    detail = client.get(f"/hr/candidates/{a.id}").json()
    assert detail["candidate"]["name"] == "Asha" and len(detail["competencies"]) == 9
    assert detail["transcript"][0]["text"] == "hello there friend"
    call_id = detail["call"]["id"]
    assert client.get(f"/hr/recordings/{call_id}").status_code == 404  # file not written yet
    rec = __import__("pathlib").Path(fake.data_dir) / "recordings/r1.wav"
    rec.parent.mkdir(parents=True)
    rec.write_bytes(b"RIFF" + b"\0" * 2000)
    res = client.get(f"/hr/recordings/{call_id}", headers={"Range": "bytes=100-199"})
    assert res.status_code == 206 and len(res.content) == 100  # the player can seek
    assert client.get("/hr/candidates/nope").status_code == 404


def test_csv_export_is_correct_and_safe(env):
    client, store, _ = env
    add_scored(store, "=HYPERLINK(evil)", 80.0, ALL)
    add_scored(store, "Bea", 60.0, ALL, notice=90)
    login(client)
    res = client.get("/hr/export.csv")
    assert res.headers["content-type"].startswith("text/csv")
    rows = list(csv.DictReader(io.StringIO(res.text)))
    assert [r["rank"] for r in rows] == ["1", "2"]
    assert rows[0]["name"] == "'=HYPERLINK(evil)"  # formula neutralised
    assert rows[1]["name"] == "Bea" and rows[1]["flags"] == "H05" and rows[1]["score"] == "60.0"


def test_webhook_sends_the_scored_candidate(env, monkeypatch):
    _, store, fake = env
    got = []

    class Hook(BaseHTTPRequestHandler):
        def do_POST(self):
            got.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            self.send_response(204)
            self.end_headers()

        def log_message(self, *a):
            pass

    server = HTTPServer(("127.0.0.1", 0), Hook)
    threading.Thread(target=server.handle_request, daemon=True).start()
    a = add_scored(store, "Asha", 50.0, ALL)
    evaluate.send_webhook(store, a.id, f"http://127.0.0.1:{server.server_port}/hook")
    server.server_close()
    [body] = got
    assert body["event"] == "candidate_scored"
    assert body["candidate"]["name"] == "Asha" and body["candidate"]["score"] == 50.0
    assert body["candidate"]["logistics"] == {"H05": "aligned"}


def test_failed_webhook_never_changes_the_candidate(env):
    _, store, _ = env
    a = add_scored(store, "Asha", 50.0, ALL)
    job = store.enqueue_job(evaluate.WEBHOOK_JOB, {"application_id": a.id})
    job.attempts = job.max_attempts
    worker._give_up(store, job, "boom")
    assert store.get(Application, a.id).status == ApplicationStatus.SCORED


# --------------------------------------------------------------------------- Phase 9


def test_delete_candidate_removes_everything_including_audio(env, tmp_path):
    from core.files import LocalFileStore
    from core.models import Job, QuestionPlan

    client, store, _ = env
    a = add_scored(store, "Asha", 70.0, ALL)
    keep = add_scored(store, "Ravi", 60.0, ALL)
    resume = LocalFileStore(tmp_path).save("resumes", b"%PDF resume", "pdf")
    app_ = store.get(Application, a.id)
    app_.resume_file = resume
    store.update(app_)
    store.insert(QuestionPlan(application_id=a.id, plan={}, model="m", prompt_version="p"))
    call = store.list(Call, application_id=a.id)[0]
    call.recording_file = f"recordings/{call.id}.wav"
    store.update(call)
    (tmp_path / "recordings").mkdir(exist_ok=True)
    audio = tmp_path / "recordings" / f"{call.id}.wav"
    audio.write_bytes(b"RIFF")
    store.enqueue_job("send_webhook", {"application_id": a.id}, f"hook:{a.id}")
    login(client)
    client.post(f"/hr/candidates/{a.id}/decision", json={"action": "shortlist", "reason": ""})

    assert client.post(f"/hr/candidates/{a.id}/delete", json={"reason": ""}).status_code == 422
    res = client.post(f"/hr/candidates/{a.id}/delete", json={"reason": "candidate asked"})
    assert res.status_code == 200, res.text

    assert not audio.exists()
    assert not (tmp_path / "files" / resume).exists()
    for cls in (Application, Call, TranscriptTurn, Evaluation, QuestionPlan, Job):
        assert all(getattr(r, "application_id", None) != a.id for r in store.list(cls)), (
            cls.__name__
        )
    assert store.list(TranscriptTurn, call_id=call.id) == []
    assert len(store.list(CompetencyScore)) == len(ALL)  # only Ravi's are left
    assert {c.name for c in store.list(Candidate)} == {"Ravi"}
    left = store.list(AuditLogEntry, entity_id=a.id)
    assert [e.action for e in left] == ["application_deleted"]  # no personal data kept
    assert "Asha" not in json.dumps(left[0].details)
    assert client.get(f"/hr/candidates/{a.id}").status_code == 404
    assert client.get(f"/hr/candidates/{keep.id}").status_code == 200


def test_retention_purge_keeps_recent_and_demo_data(env, tmp_path):
    from datetime import timedelta

    from core.privacy import purge_expired

    _, store, _ = env
    old = add_scored(store, "Old", 50.0, ALL)
    demo = add_scored(store, "Demo", 50.0, ALL)
    recent = add_scored(store, "New", 50.0, ALL)
    cand = store.get(Candidate, store.get(Application, demo.id).candidate_id)
    cand.is_demo = True
    store.update(cand)
    for a in (old, demo):
        rec = store.get(Application, a.id)
        rec.updated_at = now() - timedelta(days=100)
        store._write_atomic(store._path(Application, rec.id), rec.model_dump(mode="json"))
    assert purge_expired(store, tmp_path, 0) == 0  # 0 = keep forever
    assert purge_expired(store, tmp_path, 90) == 1
    assert {a.id for a in store.list(Application)} == {demo.id, recent.id}


def test_recording_link_expires_and_is_tied_to_one_call(env):
    from core.call_links import AUDIO_LINK_S, audio_key, check_audio_key

    client, store, _ = env
    a = add_scored(store, "Asha", 70.0, ALL)
    login(client)
    body = client.get(f"/hr/candidates/{a.id}").json()
    url = body["call"]["recording_url"]
    call_id = body["call"]["id"]
    key = url.split("k=")[1]
    assert check_audio_key(SECRET, call_id, key)
    assert not check_audio_key(SECRET, "another-call", key)
    old = audio_key(SECRET, call_id, now=1000)
    assert not check_audio_key(SECRET, call_id, old, now=1000 + AUDIO_LINK_S + 1)
    # without the cookie, the key alone opens the file (which is missing here: 404, not 401)
    client.cookies.clear()
    assert client.get(url).status_code == 404
    assert client.get(f"/hr/recordings/{call_id}?k=1.bad").status_code == 401
