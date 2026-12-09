import pytest
from pydantic import ValidationError

from core.config import REPO_ROOT, Settings


def test_supabase_url_is_switched_to_psycopg_driver():
    s = Settings(DATABASE_URL="postgresql://u:p@host:5432/postgres")
    assert s.database_url == "postgresql+psycopg://u:p@host:5432/postgres"


def test_models_are_configurable_without_code_changes():
    s = Settings(LLM_INTERVIEW_MODEL="model-a", LLM_SCORING_MODEL="model-b")
    assert (s.llm_interview_model, s.llm_scoring_model) == ("model-a", "model-b")


def test_local_json_is_the_default_data_backend():
    s = Settings(_env_file=None)
    assert s.data_backend == "json"
    assert s.data_dir == REPO_ROOT / "data"


def test_unknown_data_backend_is_rejected():
    with pytest.raises(ValidationError):
        Settings(DATA_BACKEND="mongodb")
