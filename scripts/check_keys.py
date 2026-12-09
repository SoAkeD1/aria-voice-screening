"""Test every external service with the smallest possible call. Prints PASS, FAIL or SKIP.

Run:  npm run check      (or: uv run python scripts/check_keys.py)

None of these calls costs money:
- Local data (DATA_BACKEND=json): write, read back and delete one small JSON file.
- Database: `select version()`.
- Storage: list buckets (read only).
- LiveKit: list rooms (read only, no agent minutes, no inference credits).
- LLM: one tiny prompt to each configured model (free tier).
"""

import asyncio
import sys
import time
from collections.abc import Callable
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.config import get_settings  # noqa: E402

settings = get_settings()


class Skipped(Exception):
    """This check does not apply to the current settings."""


class Missing(Exception):
    """A required variable is empty in .env."""


def need(**values: str) -> None:
    empty = [name for name, value in values.items() if not value]
    if empty:
        raise Missing("fill in " + ", ".join(empty) + " in .env")


def check_local_data() -> str:
    if settings.data_backend != "json":
        raise Skipped("DATA_BACKEND is not json")
    import json
    import os

    folder = settings.data_dir
    folder.mkdir(parents=True, exist_ok=True)
    probe, tmp = folder / "_check.json", folder / "_check.json.tmp"
    tmp.write_text(json.dumps({"ok": True}), encoding="utf-8")
    os.replace(tmp, probe)  # the same atomic write the real store will use
    ok = json.loads(probe.read_text(encoding="utf-8"))["ok"]
    probe.unlink()
    if not ok:
        raise RuntimeError("read back a different value than was written")
    return f"read/write OK in {folder}"


def skip_if_json() -> None:
    if settings.data_backend == "json":
        raise Skipped("DATA_BACKEND=json, Supabase not used yet")


def check_database() -> str:
    skip_if_json()
    need(DATABASE_URL=settings.database_url)
    from sqlalchemy import create_engine, text

    engine = create_engine(settings.database_url, connect_args={"connect_timeout": 10})
    with engine.connect() as conn:
        version = conn.execute(text("select version()")).scalar_one()
    engine.dispose()
    return version.split(" on ")[0]


def check_storage() -> str:
    skip_if_json()
    need(SUPABASE_URL=settings.supabase_url, SUPABASE_SECRET_KEY=settings.supabase_secret_key)
    import httpx

    key = settings.supabase_secret_key
    headers = {"apikey": key}
    if key.startswith("eyJ"):  # legacy service_role JWT also needs the Bearer header
        headers["Authorization"] = f"Bearer {key}"
    r = httpx.get(
        f"{settings.supabase_url.rstrip('/')}/storage/v1/bucket", headers=headers, timeout=15
    )
    if r.status_code != 200:
        raise RuntimeError(f"HTTP {r.status_code}: {r.text[:200]}")
    buckets = r.json()
    return f"{len(buckets)} bucket(s): " + (", ".join(b["name"] for b in buckets) or "none yet")


def check_livekit() -> str:
    need(
        LIVEKIT_URL=settings.livekit_url,
        LIVEKIT_API_KEY=settings.livekit_api_key,
        LIVEKIT_API_SECRET=settings.livekit_api_secret,
    )
    from livekit import api

    async def run() -> int:
        lk = api.LiveKitAPI(
            settings.livekit_url, settings.livekit_api_key, settings.livekit_api_secret
        )
        try:
            rooms = await lk.room.list_rooms(api.ListRoomsRequest())
            return len(rooms.rooms)
        finally:
            await lk.aclose()

    return f"connected, {asyncio.run(run())} active room(s)"


def check_llm(model: str) -> Callable[[], str]:
    def run() -> str:
        if settings.llm_provider != "gemini":
            raise RuntimeError(f"no check written for LLM_PROVIDER={settings.llm_provider}")
        need(GEMINI_API_KEY=settings.gemini_api_key)
        from google import genai

        client = genai.Client(api_key=settings.gemini_api_key)
        reply = client.models.generate_content(model=model, contents="Reply with the word: ready")
        return f"{model} replied {reply.text.strip()[:30]!r}"

    return run


CHECKS: list[tuple[str, Callable[[], str]]] = [
    ("Data     (local JSON files)", check_local_data),
    ("Database (Supabase Postgres)", check_database),
    ("Storage  (Supabase Storage)", check_storage),
    ("LiveKit  (Cloud project)", check_livekit),
    ("LLM      (interview model)", check_llm(settings.llm_interview_model)),
    ("LLM      (scoring model)", check_llm(settings.llm_scoring_model)),
]


def main() -> int:
    failures = skipped = 0
    for name, check in CHECKS:
        start = time.perf_counter()
        try:
            detail = check()
            status = "PASS"
        except Skipped as exc:
            detail, status = str(exc), "SKIP"
        except Missing as exc:
            detail, status = str(exc), "FAIL"
        except Exception as exc:  # report every failure, never crash halfway
            detail, status = f"{type(exc).__name__}: {str(exc)[:200]}", "FAIL"
        failures += status == "FAIL"
        skipped += status == "SKIP"
        ms = (time.perf_counter() - start) * 1000
        print(f"[{status}] {name}  ({ms:.0f} ms)  {detail}")
    ran = len(CHECKS) - skipped
    print(f"\n{ran - failures}/{ran} checks passed, {skipped} skipped.")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
