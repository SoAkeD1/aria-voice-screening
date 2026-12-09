from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest

from core.models import Application, Candidate, Job, JobStatus, now
from core.store import AlreadyExists, JsonStore, NotFound, migrations


@pytest.fixture
def store(tmp_path):
    return JsonStore(tmp_path)


def test_insert_get_update_delete(store):
    c = store.insert(Candidate(name="Demo Person", email="d@example.com", phone="1", location="X"))
    assert store.get(Candidate, c.id).name == "Demo Person"

    c.location = "Pune"
    store.update(c)
    assert store.get(Candidate, c.id).location == "Pune"

    store.delete(Candidate, c.id)
    with pytest.raises(NotFound):
        store.get(Candidate, c.id)


def test_insert_twice_is_refused(store):
    c = store.insert(Candidate(name="A", email="a@example.com", phone="1", location="X"))
    with pytest.raises(AlreadyExists):
        store.insert(c)


def test_list_filters_by_field(store):
    store.insert(Application(candidate_id="c1", role_id="r1"))
    store.insert(Application(candidate_id="c2", role_id="r1"))
    store.insert(Application(candidate_id="c3", role_id="r2"))
    assert len(store.list(Application, role_id="r1")) == 2


def test_writes_leave_no_temp_files(store, tmp_path):
    c = store.insert(Candidate(name="A", email="a@example.com", phone="1", location="X"))
    store.update(c)
    assert not list(tmp_path.rglob("*.tmp"))


def test_record_ids_cannot_escape_the_data_folder(store):
    with pytest.raises(ValueError):
        store.get(Candidate, "../../secrets")


def test_same_idempotency_key_queues_one_job(store):
    a = store.enqueue_job("score_call", {"call_id": "x"}, idempotency_key="score:x")
    b = store.enqueue_job("score_call", {"call_id": "x"}, idempotency_key="score:x")
    assert a.id == b.id
    assert len(store.list(Job)) == 1


def test_jobs_scheduled_for_later_are_not_claimed_yet(store):
    store.enqueue_job("retry", {}, run_after=now() + timedelta(minutes=5))
    assert store.claim_next_job() is None


def test_claim_marks_running_and_counts_attempts(store):
    store.enqueue_job("prepare_plan", {"application_id": "a"})
    job = store.claim_next_job()
    assert job.status == JobStatus.RUNNING and job.attempts == 1
    assert store.claim_next_job() is None  # nothing left


def test_a_job_is_never_claimed_twice_under_concurrency(store):
    for i in range(20):
        store.enqueue_job("k", {"i": i})
    with ThreadPoolExecutor(max_workers=8) as pool:
        claimed = list(pool.map(lambda _: store.claim_next_job(), range(40)))
    ids = [j.id for j in claimed if j is not None]
    assert len(ids) == 20
    assert len(set(ids)) == 20  # no duplicates


def test_old_records_are_migrated_when_read(store, monkeypatch, tmp_path):
    c = store.insert(Candidate(name="A", email="a@example.com", phone="1", location="pune"))

    def v1_to_v2(data):
        data["location"] = data["location"].upper()
        return data

    monkeypatch.setattr(migrations, "SCHEMA_VERSION", 2)
    monkeypatch.setitem(migrations.MIGRATIONS, ("candidates", 1), v1_to_v2)
    monkeypatch.setattr("core.store.json_store.SCHEMA_VERSION", 2)
    monkeypatch.setattr("core.models.SCHEMA_VERSION", 2)

    loaded = store.get(Candidate, c.id)  # the file on disk is still v1
    assert loaded.location == "PUNE"
    assert loaded.schema_version == 2


def test_missing_migration_is_a_clear_error(monkeypatch):
    monkeypatch.setattr(migrations, "SCHEMA_VERSION", 2)
    with pytest.raises(migrations.MigrationMissing, match="no migration for roles from v1"):
        migrations.migrate_record("roles", {"schema_version": 1})


def test_abandoned_running_job_is_claimed_again(tmp_path):
    from datetime import timedelta

    from core.models import Job, JobStatus, now
    from core.store import JsonStore
    from core.store.json_store import JOB_LEASE

    store = JsonStore(tmp_path)
    store.enqueue_job("k", {}, idempotency_key="x")
    job = store.claim_next_job()
    assert store.claim_next_job() is None  # still within its lease
    path = tmp_path / "jobs" / f"{job.id}.json"
    old = (now() - JOB_LEASE - timedelta(seconds=1)).isoformat().replace("+00:00", "Z")
    path.write_text(
        path.read_text(encoding="utf-8").replace(
            job.updated_at.isoformat().replace("+00:00", "Z"), old
        ),
        encoding="utf-8",
    )
    again = store.claim_next_job()
    assert again is not None and again.id == job.id and again.attempts == 2
    assert again.status == JobStatus.RUNNING and isinstance(again, Job)
