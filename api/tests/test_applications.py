"""Apply through the API, then let the worker build the plan. Offline (fake LLM)."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api import worker
from api.main import app, files_dep, store_dep
from core.files import LocalFileStore
from core.llm import FakeLLM
from core.models import Application, AuditLogEntry, Job, JobStatus, QuestionPlan, now
from core.models import ApplicationStatus as S
from core.question_plan import ProjectQuestions
from core.store import JsonStore

SYN = Path(__file__).resolve().parents[2] / "evals" / "resumes" / "synthetic"
FRESHER = SYN / "S1_fresher_Riya_Kapoor.docx"


@pytest.fixture
def env(tmp_path):
    store = JsonStore(tmp_path)
    files = LocalFileStore(tmp_path)
    app.dependency_overrides[store_dep] = lambda: store
    app.dependency_overrides[files_dep] = lambda: files
    yield TestClient(app), store, files
    app.dependency_overrides.clear()


def fake_llm():
    def respond(schema, system, prompt):
        if schema is ProjectQuestions:
            return {"main": "What went wrong with the FAQ chatbot, and what did you change?",
                    "follow_up_why": "Why did you choose that approach?",
                    "follow_up_measure": "How did you check that it worked?"}  # fmt: skip
        return {
            "projects": [{"title": "FAQ chatbot", "kind": "professional",
                          "source_sentence": "Built a FAQ chatbot over 300 HR policy pages using LangChain and a FAISS index."}],
            "skills": [{"name": "Python", "source_sentence": "Python, LangChain, FAISS, Streamlit, SQL, Git"}],
        }  # fmt: skip

    return FakeLLM(respond)


def apply(client, path=FRESHER, **over):
    role_id = client.get("/roles").json()[0]["id"]
    form = {"name": "Riya Kapoor", "email": "riya@example.com", "phone": "+91 98765 43210",
            "location": "Nagpur", "role_id": role_id, "consent": "true"} | over  # fmt: skip
    return client.post("/applications", data=form, files={"resume": (path.name, path.read_bytes())})


def test_roles_are_listed(env):
    client, _, _ = env
    roles = client.get("/roles").json()
    assert roles[0]["title"] and roles[0]["company"] == "UniAthena"


def test_apply_then_worker_builds_plan(env, monkeypatch):
    client, store, files = env
    monkeypatch.setattr(worker, "get_settings", lambda: type("S", (), {"llm_prep_model": "fake"})())
    res = apply(client)
    assert res.status_code == 201, res.text
    app_id = res.json()["application_id"]
    saved = store.get(Application, app_id)
    assert saved.status == S.APPLIED and saved.ai_screening_consent_at
    assert files.read(saved.resume_file)[:2] == b"PK"
    assert client.get(f"/applications/{app_id}/status").json()["status"] == "applied"

    assert worker.run_once(store, fake_llm()) is True
    assert store.get(Application, app_id).status == S.READY
    plan = store.list(QuestionPlan, application_id=app_id)[0].plan
    assert plan["main_project"]["title"] == "FAQ chatbot"
    status = client.get(f"/applications/{app_id}/status").json()
    assert status["status"] == "ready" and "score" not in str(status).lower()
    actions = [(e.details.get("from"), e.details.get("to")) for e in store.list(AuditLogEntry)]
    assert ("applied", "preparing") in actions and ("preparing", "ready") in actions
    assert worker.run_once(store, fake_llm()) is False  # nothing left


def test_consent_is_required(env):
    client, store, _ = env
    res = apply(client, consent="false")
    assert res.status_code == 422 and "consent" in res.json()["detail"]["fields"]
    assert store.list(Application) == []


def test_bad_fields_are_reported_per_field(env):
    client, _, _ = env
    res = apply(client, email="not-an-email", phone="12")
    fields = res.json()["detail"]["fields"]
    assert set(fields) == {"email", "phone"}


def test_scanned_resume_is_rejected_immediately(env):
    client, store, _ = env
    res = apply(client, path=SYN / "S6_scanned_no_text.pdf")
    assert res.status_code == 422 and "scanned" in res.json()["detail"]["fields"]["resume"]
    assert store.list(Application) == [] and store.list(Job) == []


def test_duplicate_application_is_refused(env):
    client, _, _ = env
    assert apply(client).status_code == 201
    assert apply(client, email="RIYA@example.com").status_code == 409


def test_failed_job_retries_then_marks_application_failed(env):
    client, store, _ = env
    app_id = apply(client).json()["application_id"]

    def broken(schema, system, prompt):
        raise RuntimeError("provider down")

    for _ in range(3):
        job = store.list(Job)[0]
        store.update(job.model_copy(update={"run_after": now()}))
        worker.run_once(store, FakeLLM(broken))
    job = store.list(Job)[0]
    assert job.status == JobStatus.FAILED and job.attempts == 3
    saved = store.get(Application, app_id)
    assert saved.status == S.FAILED and "provider down" in saved.status_reason
    assert client.get(f"/applications/{app_id}/status").json()["status"] == "failed"


def test_unknown_application_is_404(env):
    client, _, _ = env
    assert client.get("/applications/nope/status").status_code == 404


def test_empty_form_reports_every_field(env):
    client, _, _ = env
    res = client.post("/applications", data={})
    fields = res.json()["detail"]["fields"]
    assert res.status_code == 422
    assert set(fields) == {"name", "email", "phone", "location", "consent", "resume"}
    assert fields["name"] == "Please fill this in."


@pytest.fixture
def lk_settings(monkeypatch):
    from api import main

    fake = main.settings.model_copy(
        update={"livekit_url": "wss://test.livekit.cloud", "livekit_api_key": "APItest",
                "livekit_api_secret": "s" * 40}
    )  # fmt: skip
    monkeypatch.setattr(main, "settings", fake)
    monkeypatch.setattr(worker, "get_settings", lambda: type("S", (), {"llm_prep_model": "fake"})())
    return fake


def call_link(client, app_id):
    return client.get(f"/applications/{app_id}/status").json().get("call_link")


def join(client, link):
    path, _, key = link.partition("?k=")
    app_id = path.rsplit("/", 1)[-1]
    return client.post(f"/applications/{app_id}/call", params={"k": key})


def test_call_link_and_token(env, lk_settings):
    from livekit import api as lk

    client, store, _ = env
    app_id = apply(client).json()["application_id"]
    assert call_link(client, app_id) is None  # not prepared yet: no link
    worker.run_once(store, fake_llm())
    link = call_link(client, app_id)
    assert link.startswith(f"/call/{app_id}?k=")
    res = join(client, link)
    assert res.status_code == 200, res.text
    body = res.json()
    claims = lk.TokenVerifier("APItest", "s" * 40).verify(body["token"])
    assert claims.video.room == body["room"] and claims.video.room_join and not body["rejoin"]
    dispatch = claims.room_config.agents[0]
    assert dispatch.agent_name == lk_settings.agent_name and app_id in dispatch.metadata
    # the room outlives a dropped candidate for the whole rejoin wait (LiveKit's default is 20 s)
    from core.calls import REJOIN_WINDOW_S

    assert claims.room_config.departure_timeout > REJOIN_WINDOW_S
    assert client.post(f"/applications/{app_id}/call", params={"k": "1.bad"}).status_code == 403
    assert client.post(f"/applications/{app_id}/call").status_code == 403
    assert client.post("/applications/nope/call").status_code == 404


def test_expired_call_link(env, lk_settings, monkeypatch):
    from core import call_links

    client, store, _ = env
    app_id = apply(client).json()["application_id"]
    worker.run_once(store, fake_llm())
    link = call_link(client, app_id)
    later = __import__("time").time() + (call_links.LINK_DAYS + 1) * 86400
    monkeypatch.setattr(call_links.time, "time", lambda: later)
    assert join(client, link).status_code == 410


def test_rejoin_goes_back_to_the_same_room(env, lk_settings):
    from core.models import Call

    client, store, _ = env
    app_id = apply(client).json()["application_id"]
    worker.run_once(store, fake_llm())
    link = call_link(client, app_id)
    first = join(client, link).json()
    # the voice worker started the call in that room
    store.insert(
        Call(application_id=app_id, started_at=now(), heartbeat_at=now(), room=first["room"])
    )
    app = store.get(Application, app_id)
    app.status = S.IN_CALL
    store.update(app)
    again = join(client, call_link(client, app_id)).json()
    assert again["room"] == first["room"] and again["rejoin"] is True


def test_worker_death_leaves_a_clear_status(env):
    from datetime import timedelta

    from core.calls import close_abandoned_calls
    from core.models import Call

    client, store, _ = env
    app_id = apply(client).json()["application_id"]
    app = store.get(Application, app_id)
    app.status = S.IN_CALL
    store.update(app)
    old = now() - timedelta(minutes=3)
    store.insert(Call(application_id=app_id, started_at=old, heartbeat_at=old, room="r1"))
    store.insert(Call(application_id=app_id, started_at=now(), heartbeat_at=now(), room="r2"))
    assert close_abandoned_calls(store) == 1  # only the call with a stale heartbeat
    saved = store.get(Application, app_id)
    assert saved.status == S.INCOMPLETE and "unexpectedly" in saved.status_reason
    assert close_abandoned_calls(store) == 0  # safe to run again


def test_jobs_cut_off_by_a_stopped_worker_run_again(env):
    client, store, _ = env
    apply(client)
    job = store.claim_next_job()  # running, then the worker "dies"
    assert worker.requeue_orphans(store) == 1
    assert store.get(Job, job.id).status == JobStatus.QUEUED
    assert worker.requeue_orphans(store) == 0


def test_apply_is_rate_limited_per_address(env, monkeypatch):
    from api import main
    from api.limits import RateLimiter

    client, _, _ = env
    monkeypatch.setattr(main, "apply_limiter", RateLimiter(2))
    assert apply(client, email="a1@example.com").status_code == 201
    assert apply(client, email="a2@example.com").status_code == 201
    res = apply(client, email="a3@example.com")
    assert res.status_code == 429
    assert "try again" in res.json()["detail"]["message"]


def test_rate_limit_window_slides():
    from fastapi import HTTPException

    from api.limits import RateLimiter

    lim = RateLimiter(1, window_s=10)
    lim.check("x", now=0)
    with pytest.raises(HTTPException) as exc:
        lim.check("x", now=5)
    assert exc.value.status_code == 429
    lim.check("y", now=5)  # other addresses are separate
    lim.check("x", now=11)


def test_daily_call_budget_stops_new_calls_but_not_rejoins(env, lk_settings, monkeypatch):
    from api import main
    from core.models import Call

    client, store, _ = env
    monkeypatch.setattr(
        main, "settings", lk_settings.model_copy(update={"daily_call_budget_usd": 0.3,
                                                         "call_cost_usd": 0.15})
    )  # fmt: skip
    store.insert(Call(application_id="other", channel="browser"))
    store.insert(Call(application_id="other", channel="text"))  # text tests are free
    app_id = apply(client).json()["application_id"]
    worker.run_once(store, fake_llm())
    link = call_link(client, app_id)
    store.insert(Call(application_id="other", channel="browser"))  # 2 calls = the 0.30 budget
    res = join(client, link)
    assert res.status_code == 503
    assert "paused for today" in res.json()["detail"]["message"]
    # a call already in progress can always be rejoined
    store.insert(Call(application_id=app_id, started_at=now(), heartbeat_at=now(), room="r9"))
    app = store.get(Application, app_id)
    app.status = S.IN_CALL
    store.update(app)
    assert join(client, link).json()["room"] == "r9"


def test_client_address_ignores_made_up_forwarded_entries():
    from types import SimpleNamespace

    from api.limits import client_address

    req = SimpleNamespace(
        headers={"x-forwarded-for": "1.1.1.1, 203.0.113.7"},
        client=SimpleNamespace(host="127.0.0.1"),
    )
    trusting = SimpleNamespace(trust_forwarded_for=True)
    assert client_address(req, trusting) == "203.0.113.7"
    assert client_address(req, SimpleNamespace(trust_forwarded_for=False)) == "127.0.0.1"
