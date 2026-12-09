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
