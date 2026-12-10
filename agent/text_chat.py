"""Talk to Aria in the terminal. The same interview brain the voice agent will use.

    uv run python -m agent.text_chat                    # demo: resume S1 (fresher), nothing saved
    uv run python -m agent.text_chat --resume PATH      # any PDF/DOCX resume, nothing saved
    uv run python -m agent.text_chat --application ID   # a real application in "ready" status

Press Enter on an empty line to simulate silence. Ctrl+C to quit.
"""

import argparse
import json
import sys
import textwrap
from pathlib import Path

from core.config import get_settings
from core.interview.session import InterviewSession
from core.llm import LLMError, get_llm
from core.question_plan import build_plan
from core.resume_extract import extract_facts
from core.resume_text import extract
from core.roles import load_role
from core.store import get_store

SAVED_PLANS = Path(__file__).resolve().parents[1] / "evals/results/phase2_resumes.json"
DEMO_RESUME = (
    Path(__file__).resolve().parents[1] / "evals/resumes/synthetic/S1_fresher_Riya_Kapoor.docx"
)


def session_from_resume(path: Path, llm, live_llm, settings) -> InterviewSession:
    role = load_role("ai_engineer").config
    resume = extract(path.read_bytes(), path.name)
    print("Reading the resume and preparing questions...", flush=True)
    first = resume.text.split()[0]
    try:
        facts = extract_facts(resume, llm, settings.llm_prep_model)
        plan = build_plan(facts, resume.text, role, "Pune", llm, settings.llm_prep_model)
        plan_json = plan.model_dump(mode="json")
    except LLMError as exc:
        # Preparing needs the LLM. If it is unavailable (for example the free daily quota is used
        # up), use the plan saved for this resume by the Phase 2 evaluation, if there is one.
        plan_json = saved_plan(path.name)
        if plan_json is None:
            sys.exit(f"Could not prepare questions: the LLM is unavailable ({str(exc)[:90]}...).")
        print("(LLM unavailable, so using the question plan saved for this resume.)", flush=True)
    return InterviewSession(role, plan_json, first, live_llm, settings.llm_interview_model)


def saved_plan(file_name: str) -> dict | None:
    if not SAVED_PLANS.exists():
        return None
    rows = json.loads(SAVED_PLANS.read_text(encoding="utf-8"))
    return next((r["plan"] for r in rows if r.get("file") == file_name and "plan" in r), None)


def show(who: str, text: str) -> None:
    print(
        textwrap.fill(
            text, width=90, initial_indent=f"{who}: ", subsequent_indent=" " * (len(who) + 2)
        )
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--resume", type=Path)
    parser.add_argument("--application")
    args = parser.parse_args()

    settings, llm, live_llm = get_settings(), get_llm(), get_llm(live=True)
    if args.application:
        session = InterviewSession.for_application(
            get_store(), args.application, live_llm, settings.llm_interview_model
        )
    else:
        session = session_from_resume(args.resume or DEMO_RESUME, llm, live_llm, settings)

    move = session.start()
    while True:
        show("Aria", move.text)
        if move.end:
            break
        try:
            reply = input("You:  ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n(stopped)")
            sys.exit(0)
        move = session.reply(reply) if reply else session.silence()

    ctl = session.ctl
    print(f"\n-- ended: {move.outcome}; phase {ctl.phase}; about {ctl.elapsed_s / 60:.1f} min")
    print(f"-- facts: {ctl.facts.model_dump(exclude_none=True)}")
    print(f"-- flags: {ctl.flags or 'none'}")


if __name__ == "__main__":
    main()
