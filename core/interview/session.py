"""One interview: controller + LLM + storage. Used by the terminal chat, the simulator and,
in Phase 4, the voice agent (which will supply real timings instead of estimated ones).
"""

import logging

from core.evaluate import queue_scoring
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
    "time_limit": (ApplicationStatus.INCOMPLETE, "the call reached its time limit"),
}


def spoken_first_name(full_name: str) -> str:
    """The first name as Aria should say it. Speech engines spell out words in capitals
    ("ANANYA" is read S-H-R-I-M-O-N), so a name typed all in capitals or all in small letters
    becomes "Ananya". Mixed case the candidate chose ("DeSouza", "McKay") is kept."""
    first = full_name.split()[0] if full_name.split() else ""
    if first.isupper() or first.islower():
        return first.title()
    return first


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
        room: str | None = None,
    ):
        self.ctl = InterviewController(role, plan, first_name)
        self.llm, self.model = llm, model
        self.store, self.application_id = store, application_id
        self.history: list[tuple[str, str]] = []
        self.analyses: list[TurnAnalysis] = []
        self.call: Call | None = None
        self.channel = channel
        self.room = room
        self.prompt_version = PROMPT_VERSION

    @classmethod
    def for_application(
        cls,
        store: Store,
        application_id: str,
        llm: LLM,
        model: str,
        channel: str = "text",
        room: str | None = None,
    ) -> "InterviewSession":
        app = store.get(Application, application_id)
        role = load_role(store.get(Role, app.role_id).config_key).config
        plans = store.list(QuestionPlan, application_id=app.id)
        if not plans:
            raise ValueError("this application has no question plan yet")
        first = spoken_first_name(store.get(Candidate, app.candidate_id).name)
        return cls(
            role, plans[0].plan, first, llm, model,
            store=store, application_id=app.id, channel=channel, room=room,
        )  # fmt: skip

    # ------------------------------------------------------------------ turns

    def start(self) -> Move:
        if self.store and self.application_id:
            # Create the call record first: if that fails, the status is not left "in call".
            call = Call(
                application_id=self.application_id, channel=self.channel, started_at=now(),
                room=self.room, heartbeat_at=now(),
            )  # fmt: skip
            app = self.store.get(Application, self.application_id)
            if app.status in (ApplicationStatus.RESCHEDULED, ApplicationStatus.INCOMPLETE):
                transition(
                    self.store, self.application_id, ApplicationStatus.READY, actor=Actor.SYSTEM,
                    actor_name="interviewer", reason="candidate started the call again",
                )  # fmt: skip
            transition(
                self.store,
                self.application_id,
                ApplicationStatus.IN_CALL,
                actor=Actor.SYSTEM,
                actor_name="interviewer",
            )
            self.call = self.store.insert(call)
        return self._agent(self.ctl.start())

    def analyse(self, text: str) -> tuple[TurnAnalysis, bool]:
        """Read a reply without changing any state, so a voice call can start this early, while
        the turn detector is still waiting. Returns (analysis, llm_failed)."""
        history = [*self.history, ("Candidate", text)]
        try:
            return analyse_turn(self.ctl, text, history, self.llm, self.model), False
        except LLMError as exc:
            log.warning("turn analysis failed: %s", exc)
            return fallback_analysis(text, self.ctl.current.kind), True

    def reply(
        self,
        text: str,
        early: tuple[TurnAnalysis, bool] | None = None,
        span_ms: tuple[int, int] | None = None,
    ) -> Move:
        """`early`: a result of `analyse(text)` started before the turn ended (voice only).
        `span_ms`: when the candidate really started and stopped speaking, from call start."""
        analysis, failed = early if early is not None else self.analyse(text)
        self._record("candidate", text, self.ctl.speech_seconds(text), span_ms=span_ms)
        if failed and "llm_error" not in self.ctl.flags:
            self.ctl.flags.append("llm_error")
        self.analyses.append(analysis)
        return self._agent(self.ctl.on_candidate(text, analysis, llm_failed=failed))

    def welcome_back(self) -> Move:
        """The candidate rejoined after a drop: repeat the open question. No state changes."""
        ctl = self.ctl
        text = ctl._fill(
            ctl.lines["welcome_back"], question=ctl.current.text if ctl.current else ""
        )
        move = Move(text=text, action="repeat", phase=ctl.phase)
        self._record("agent", move.text, ctl.speech_seconds(move.text), phase=move.phase)
        return move

    def time_limit(self) -> Move | None:
        if self.ctl.ended:
            return None
        return self._agent(self.ctl.time_limit_close())

    def set_turn_times(self, index: int, start_ms: int, end_ms: int) -> None:
        """Voice: replace a turn's estimated times with when it was really spoken."""
        if not self.call or start_ms < 0 or end_ms < start_ms:
            return
        for turn in self.store.list(TranscriptTurn, call_id=self.call.id, index=index):
            turn.started_ms, turn.ended_ms = start_ms, end_ms
            self.store.update(turn)

    def heartbeat(self) -> None:
        """Called by the voice worker every few seconds; a stale heartbeat means the worker
        died, and the job worker then closes the call with a clear status."""
        if self.call and not self.ctl.ended:
            self.call.heartbeat_at = now()
            self.store.update(self.call)

    def recording_saved(self, path: str, offset_ms: int) -> None:
        if self.call:
            self.call.recording_file, self.call.recording_offset_ms = path, offset_ms
            self.store.update(self.call)

    def technical_failure(self) -> Move | None:
        """Close as a technical problem and save it. None if the call had already ended."""
        if self.ctl.ended:
            return None
        return self._agent(self.ctl.technical_close())

    def set_elapsed(self, seconds: float) -> None:
        """Voice calls pass the real time since the call started; text uses estimates."""
        self.ctl.elapsed_s = seconds

    def silence(self, seconds: float = 8.0) -> Move:
        self.ctl.add_time(seconds)
        return self._agent(self.ctl.on_silence())

    # ------------------------------------------------------------------ storage

    def _agent(self, move: Move) -> Move:
        self._record("agent", move.text, self.ctl.speech_seconds(move.text), phase=move.phase)
        if move.end:
            self._finish(move)
        return move

    def _record(
        self,
        speaker: str,
        text: str,
        seconds: float,
        phase: int | None = None,
        span_ms: tuple[int, int] | None = None,
    ) -> None:
        start_ms = int(self.ctl.elapsed_s * 1000)
        self.ctl.add_time(seconds)
        end_ms = int(self.ctl.elapsed_s * 1000)
        if span_ms is not None and 0 <= span_ms[0] <= span_ms[1]:
            start_ms, end_ms = span_ms
        self.history.append(("Aria" if speaker == "agent" else "Candidate", text))
        if self.call:
            self.store.insert(
                TranscriptTurn(
                    call_id=self.call.id, index=len(self.history) - 1, speaker=speaker, text=text,
                    phase=phase or self.ctl.phase, started_ms=start_ms, ended_ms=end_ms,
                )
            )  # fmt: skip
        if self.call and self.ctl.recording_consent and not self.call.recording_consent_at:
            self.call.recording_consent_at = now()
            self.store.update(self.call)  # saved at once: the consent time is evidence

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
        if self.channel != "text":
            queue_scoring(self.store, call, status)
