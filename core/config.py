"""Settings for every part of Aria, read from environment variables or the .env file.

Every provider sits behind a setting (design decision 9). Changing a model or
provider is an edit to .env, never to code.

This module is part of `core/`, so it must not import LiveKit or FastAPI.
"""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=REPO_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Where records and files are kept.
    #   json     = local JSON files and files under DATA_DIR (no account needed; default for now)
    #   supabase = Supabase Postgres + private Storage (added later)
    data_backend: Literal["json", "supabase"] = Field(default="json", alias="DATA_BACKEND")
    data_dir: Path = Field(default=REPO_ROOT / "data", alias="DATA_DIR")

    # Database (Supabase Postgres). Use the "Session pooler" connection string.
    database_url: str = Field(default="", alias="DATABASE_URL")

    # File storage (Supabase Storage, private buckets).
    supabase_url: str = Field(default="", alias="SUPABASE_URL")
    supabase_secret_key: str = Field(default="", alias="SUPABASE_SECRET_KEY")

    # LiveKit Cloud: one project key covers rooms, agents and LiveKit Inference.
    livekit_url: str = Field(default="", alias="LIVEKIT_URL")
    livekit_api_key: str = Field(default="", alias="LIVEKIT_API_KEY")
    livekit_api_secret: str = Field(default="", alias="LIVEKIT_API_SECRET")

    # Text LLMs. The interviewer must be fast; the scorer must be strong.
    llm_provider: str = Field(default="gemini", alias="LLM_PROVIDER")
    gemini_api_key: str = Field(default="", alias="GEMINI_API_KEY")
    # Optional key from a second Google project (its own free daily quota). Used only after the
    # main key reports its daily quota is used up.
    gemini_api_key_backup: str = Field(default="", alias="GEMINI_API_KEY_BACKUP")

    @property
    def gemini_api_keys(self) -> list[str]:
        return [k for k in (self.gemini_api_key, self.gemini_api_key_backup) if k]

    llm_interview_model: str = Field(default="gemini-3.5-flash-lite", alias="LLM_INTERVIEW_MODEL")
    llm_scoring_model: str = Field(default="gemini-3.6-flash", alias="LLM_SCORING_MODEL")
    # Before the call (resume reading, question plan). Lite: the free daily quota of the stronger
    # model is small (about 20 calls) and is kept for scoring.
    llm_prep_model: str = Field(default="gemini-3.5-flash-lite", alias="LLM_PREP_MODEL")

    # Voice (Phase 4). Speech in and out go through LiveKit Inference with the LiveKit key above.
    # Model strings are "provider/model", as in the LiveKit Inference docs.
    agent_name: str = Field(default="aria", alias="AGENT_NAME")
    stt_model: str = Field(default="deepgram/nova-3", alias="STT_MODEL")
    stt_language: str = Field(default="en-IN", alias="STT_LANGUAGE")
    # Used only if the main STT provider fails. Another provider, so one outage is not two.
    stt_fallback_model: str = Field(
        default="assemblyai/universal-3-6-pro", alias="STT_FALLBACK_MODEL"
    )
    tts_model: str = Field(default="cartesia/sonic-3", alias="TTS_MODEL")
    tts_voice: str = Field(default="", alias="TTS_VOICE")  # empty = the model's default voice
    tts_language: str = Field(default="en", alias="TTS_LANGUAGE")
    # Candidates pause to think: wait at least this long after speech before replying, and up to
    # max_delay when the turn detector thinks the sentence is unfinished.
    endpoint_min_delay: float = Field(default=0.6, alias="ENDPOINT_MIN_DELAY")  # yes/no answers
    endpoint_open_min_delay: float = Field(default=1.2, alias="ENDPOINT_OPEN_MIN_DELAY")  # stories
    endpoint_max_delay: float = Field(default=4.0, alias="ENDPOINT_MAX_DELAY")
    # Sarvam, used only by the STT comparison script.
    # HR login (Phase 7). HR_USERS: email=scrypt-hash pairs, comma separated; make a hash with
    # `uv run python -m core.hr_auth`. SESSION_SECRET signs login cookies (32+ characters).
    hr_users: str = Field(default="", alias="HR_USERS")
    session_secret: str = Field(default="", alias="SESSION_SECRET")
    # Newly scored candidates are POSTed here as JSON (Slack, Sheets, an ATS). Empty = off.
    webhook_url: str = Field(default="", alias="WEBHOOK_URL")
    sarvam_api_key: str = Field(default="", alias="SARVAM_API_KEY")

    # Privacy and limits (Phase 9).
    # Applications untouched for this many days are deleted with all their data. 0 = keep.
    retention_days: int = Field(default=90, alias="RETENTION_DAYS")
    # Daily spending limit on calls: new calls stop for the day once the estimated voice cost of
    # today's calls reaches the budget. CALL_COST_USD is measured from real usage (docs/costs.md).
    daily_call_budget_usd: float = Field(default=2.0, alias="DAILY_CALL_BUDGET_USD")
    call_cost_usd: float = Field(default=0.15, alias="CALL_COST_USD")
    # Per client address, per hour.
    apply_rate_per_hour: int = Field(default=5, alias="APPLY_RATE_PER_HOUR")
    call_rate_per_hour: int = Field(default=20, alias="CALL_RATE_PER_HOUR")
    # Behind a hosting proxy the client address is in X-Forwarded-For. Turn on only there:
    # anywhere else a client could write that header itself.
    # Adds clearly labelled sample candidates at start-up (core/demo.py), so a demo dashboard is
    # never empty. They need no LLM call.
    demo_mode: bool = Field(default=False, alias="DEMO_MODE")
    # Shown on the privacy notice: where candidates ask for a copy or deletion of their data.
    privacy_contact: str = Field(default="", alias="PRIVACY_CONTACT")
    trust_forwarded_for: bool = Field(default=False, alias="TRUST_FORWARDED_FOR")

    @property
    def daily_call_limit(self) -> int:
        if self.call_cost_usd <= 0:
            return 10_000
        return int(self.daily_call_budget_usd / self.call_cost_usd)

    # Local services.
    api_port: int = Field(default=8000, alias="API_PORT")
    web_origin: str = Field(default="http://localhost:3000", alias="WEB_ORIGIN")

    @field_validator("data_dir")
    @classmethod
    def relative_to_repo(cls, value: Path) -> Path:
        """A relative DATA_DIR is read from the repo root, not from wherever a command runs."""
        return value if value.is_absolute() else REPO_ROOT / value

    @field_validator("database_url")
    @classmethod
    def use_psycopg_driver(cls, value: str) -> str:
        """Supabase gives `postgresql://...`; SQLAlchemy needs to be told to use psycopg 3."""
        for prefix in ("postgresql://", "postgres://"):
            if value.startswith(prefix):
                return "postgresql+psycopg://" + value[len(prefix) :]
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
