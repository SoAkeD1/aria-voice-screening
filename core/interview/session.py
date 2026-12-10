"""One interview: controller + LLM + storage. Used by the terminal chat, the simulator and,
in Phase 4, the voice agent (which will supply real timings instead of estimated ones).
"""

import logging

from core.interview.analysis import TurnAnalysis
from core.interview.controller import InterviewController, Move
from core.interview.fallback import fallback_analysis
from core.interview.turn import PROMPT_VERSION, analyse_turn
from core.llm import LLM, LLMError
from core.models import (
    Actor,
    Application,
    ApplicationStatus,
    Call,
    Candidate,
    QuestionPlan,
    Role,
    TranscriptTurn,
    now,
)
from core.roles import RoleConfig, load_role
from core.status import transition
from core.store.base import Store

log = logging.getLogger(__name__)

OUTCOME_STATUS = {
    "completed": (ApplicationStatus.SCORING, "interview completed"),
    "rescheduled": (ApplicationStatus.RESCHEDULED, "candidate asked to talk at another time"),
    "declined_recording": (ApplicationStatus.DECLINED, "refused recording; needs human follow-up"),
    "stopped": (ApplicationStatus.DECLINED, "candidate chose to stop the interview"),
    "no_response": (ApplicationStatus.INCOMPLETE, "no response from the candidate"),
    "technical_error": (
        ApplicationStatus.INCOMPLETE,
        "technical problem during the call; contact the candidate",
    ),
}


class InterviewSession:
    def __init__(
        self,
        role: RoleConfig,
        plan: dict | None,
        first_name: str,
        llm: LLM,
        model: str,
        *,
        store: Store | None = None,
        application_id: str | None = None,
        channel: str = "text",
    ):
        self.ctl = InterviewController(role, plan, first_name)
        self.llm, self.model = llm, model
        self.store, self.application_id = store, application_id
        self.history: list[tuple[str, str]] = []
        self.analyses: list[TurnAnalysis] = []
        self.call: Call | None = None
        self.channel = channel
        self.prompt_version = PROMPT_VERSION

    @classmethod
    def for_application(
        cls, store: Store, application_id: str, llm: LLM, model: str
    ) -> "InterviewSession":
        app = store.get(Application, application_id)
        role = load_role(store.get(Role, app.role_id).config_key).config
        plans = store.list(QuestionPlan, application_id=app.id)
        if not plans:
            raise ValueError("this application has no question plan yet")
        first = store.get(Candidate, app.candidate_id).name.split()[0]
        return cls(role, plans[0].plan, first, llm, model, store=store, application_id=app.id)

    # ------------------------------------------------------------------ turns

    def start(self) -> Move:
        if self.store and self.application_id:
            transition(
                self.store,
                self.application_id,
                ApplicationStatus.IN_CALL,
                actor=Actor.SYSTEM,
                actor_name="interviewer",
            )
            self.call = self.store.insert(
                Call(application_id=self.application_id, channel=self.channel, started_at=now())
            )
        return self._agent(self.ctl.start())

    def reply(self, text: str) -> Move:
        self._record("candidate", text, self.ctl.speech_seconds(text))
        failed = False
        try:
            analysis = analyse_turn(self.ctl, text, self.history, self.llm, self.model)
        except LLMError as exc:
            log.warning("turn analysis failed: %s", exc)
            if "llm_error" not in self.ctl.flags:
                self.ctl.flags.append("llm_error")
            analysis, failed = fallback_analysis(text, self.ctl.current.kind), True
        self.analyses.append(analysis)
        return self._agent(self.ctl.on_candidate(text, analysis, llm_failed=failed))

    def silence(self, seconds: float = 8.0) -> Move:
        self.ctl.add_time(seconds)
        return self._agent(self.ctl.on_silence())

    # ------------------------------------------------------------------ storage

    def _agent(self, move: Move) -> Move:
        self._record("agent", move.text, self.ctl.speech_seconds(move.text), phase=move.phase)
        if move.end:
            self._finish(move)
        return move

    def _record(self, speaker: str, text: str, seconds: float, phase: int | None = None) -> None:
        start_ms = int(self.ctl.elapsed_s * 1000)
        self.ctl.add_time(seconds)
        self.history.append(("Aria" if speaker == "agent" else "Candidate", text))
        if self.call:
            self.store.insert(
                TranscriptTurn(
                    call_id=self.call.id, index=len(self.history) - 1, speaker=speaker, text=text,
                    phase=phase or self.ctl.phase, started_ms=start_ms, ended_ms=int(self.ctl.elapsed_s * 1000),
                )
            )  # fmt: skip
        if self.call and self.ctl.recording_consent and not self.call.recording_consent_at:
            self.call.recording_consent_at = now()

    def _finish(self, move: Move) -> None:
        if not (self.store and self.call):
            return
        call = self.call
        call.ended_at, call.end_reason, call.current_phase = now(), move.outcome, self.ctl.phase
        call.collected_facts = self.ctl.facts.model_dump(exclude_none=True)
        call.flags, call.asked_targets = list(self.ctl.flags), list(self.ctl.asked_targets)
        self.store.update(call)
        status, reason = OUTCOME_STATUS[move.outcome]
        transition(
            self.store,
            self.application_id,
            status,
            actor=Actor.SYSTEM,
            actor_name="interviewer",
            reason=reason,
        )
