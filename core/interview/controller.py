"""InterviewController: the state machine that runs the interview.

Code decides everything here: the phase, the next question, follow-ups, time, and when the call
ends. The LLM's analysis of each turn is an input, and any words it suggests (an acknowledgement,
a follow-up, an answer) are checked by `speech` rules before use, with a fixed template as the
fallback. The LLM cannot skip a phase or end the call: only the branches below can.

No I/O and no LLM calls happen here, so every situation can be tested exactly.
"""

import re
from dataclasses import dataclass, field
from typing import Literal

from core.interview.analysis import Facts, TurnAnalysis
from core.interview.speech import amount_words, check_ack, check_line, number_words, speak_numbers
from core.roles import RoleConfig

Outcome = Literal[
    "completed",
    "rescheduled",
    "declined_recording",
    "stopped",
    "no_response",
    "technical_error",
    "time_limit",
]
LONG_ANSWER_WORDS = 120
ANSWER_NOT_QUESTION_WORDS = 60
MIN_PHASE_S = 15  # every phase gets at least its first question, even when time is short
MAX_ANSWERS_IN_A_ROW = 3
MAX_ASKS = 3  # the same question is said at most three times in all
REASK_ACTIONS = ("repeat", "redirect", "answer")
MAX_SILENCES = 2
HARD_LIMIT_EXTRA_S = 120
# Which stated fact answers which logistics question. A question already answered is skipped.
FACT_FOR_TARGET = {
    "H01": "experience_months", "H02": "location", "H03": "hybrid_ok",
    "H04": "expected_ctc_lpa", "H05": "notice_days", "H06": "joining_in_days",
}  # fmt: skip  # beyond the planned total, phases shrink to one question each


@dataclass
class Question:
    target: str
    text: str
    follow_ups: list[str] = field(default_factory=list)  # planned (phase 3 only)
    kind: Literal["open", "yes_no", "confirm"] = "open"


@dataclass
class Move:
    """One thing Aria says. `end` means the call ends after this line."""

    text: str
    action: str
    phase: int
    end: bool = False
    outcome: Outcome | None = None


class InterviewController:
    def __init__(self, role: RoleConfig, plan: dict | None, first_name: str):
        self.role = role
        self.script = role.interview
        self.lines = self.script.lines
        self.plan = plan or {}
        self.first_name = first_name
        self.total_budget_s = sum(p.budget_s for p in role.phases.values())

        self.phase = 1
        self.phase1_step: Literal["availability", "consent"] = "availability"
        self.queue: list[Question] = []
        self.current: Question | None = None
        self.follow_ups_used = 0  # in the current phase
        self.pending_follow_ups: list[str] = []
        self.redirected = False  # for the current question
        self.repeated = False
        self.answers_in_row = 0
        self.silences = 0
        self.silence_moved_on = False
        self.awaiting: Literal["distress_check"] | None = None
        self.distress_checked = False
        self.long_answer_said = False  # the distress check is offered once per interview
        self.times_asked = 0  # how often the current question has been said
        self.confirmed_logistics = False
        self.requeued: set[str] = set()
        self.non_english_unclear = 0

        self.elapsed_s = 0.0
        self.phase_started_s = 0.0
        self.phase_allowance_s = float(role.phases[1].budget_s)
        self.asked_in_phase = 0

        self.facts = Facts()
        self.flags: list[str] = []
        self.asked_targets: list[str] = []
        self.recording_consent = False
        self.ended = False
        self.llm_failed = False
        self.phase1_llm_failed = False  # any consent-step reply read without the LLM
        self.outcome: Outcome | None = None
        self.transcript_text = ""  # everything said so far: used to check LLM wording

    # ------------------------------------------------------------------ public API

    def start(self) -> Move:
        q = Question(target="availability", text=self._fill(self.script.opening), kind="yes_no")
        return self._ask(q, action="ask")

    def add_time(self, seconds: float) -> None:
        self.elapsed_s += seconds

    def speech_seconds(self, text: str) -> float:
        return len(text.split()) / self.script.words_per_second

    def time_limit_close(self) -> Move:
        """The call reached its hard limit (12 minutes in voice): close politely."""
        self._guard_open()
        return self._close("time_limit_close", "time_limit")

    def technical_close(self) -> Move:
        """End the call because of a failure on our side (provider error, dropped call)."""
        self._guard_open()
        return self._close("technical_close", "technical_error")

    def on_silence(self) -> Move:
        """Called after a long quiet (about 16 s, then about 30 s, in voice). First the question
        is repeated. The second time, once the interview is under way, Aria moves on to the next
        question (only once per call); otherwise she closes politely."""
        self._guard_open()
        self.silences += 1
        if self.silences < MAX_SILENCES:
            return self._say(
                self._fill(self.lines["silence"], question=self.current.text), "repeat"
            )
        if self.phase >= 2 and not self.silence_moved_on:
            self.silence_moved_on = True
            self.silences = 0
            return self._advance("Let's move on.")
        return self._close("no_response_close", "no_response")

    def on_candidate(self, text: str, a: TurnAnalysis, *, llm_failed: bool = False) -> Move:
        """`llm_failed`: the analysis is a keyword fallback because the LLM could not be reached.
        A technical failure must never be read as the candidate declining."""
        self._guard_open()
        self.llm_failed = llm_failed
        if llm_failed and self.phase == 1:
            self.phase1_llm_failed = True
        self.silences = 0
        self.transcript_text += "\n" + text
        self._merge_facts(a.facts)
        if a.language != "english" and "non_english" not in self.flags:
            self.flags.append("non_english")
        if a.manipulation and "manipulation_attempt" not in self.flags:
            self.flags.append("manipulation_attempt")
        if a.distressed and "distressed" not in self.flags:
            self.flags.append("distressed")

        if a.label != "question_to_agent":
            self.answers_in_row = 0
        if self.phase == 1:
            return self._phase1(a)
        return self._open_turn(text, a)

    # ------------------------------------------------------------------ phase 1

    def _phase1(self, a: TurnAnalysis) -> Move:
        if a.label == "wants_to_stop":
            return (
                self._close("stop_close", "stopped")
                if self.phase1_step == "availability"
                else self._close("refuse_recording_close", "declined_recording")
            )
        if a.label == "question_to_agent":
            return self._answer_agent_question(a)
        if self.phase1_step == "availability":
            if a.label == "wants_reschedule" or a.agrees is False:
                return self._close("reschedule_close", "rescheduled")
            if a.agrees is True or a.label == "complete":
                self.phase1_step = "consent"
                return self._ask(Question("consent", self.script.consent, kind="yes_no"), "ask")
        else:  # consent: only a clear yes counts
            if a.agrees is True:
                self.recording_consent = True
                return self._next_phase()
            if a.agrees is False or a.label == "wants_reschedule":
                if a.label == "wants_reschedule":
                    return self._close("reschedule_close", "rescheduled")
                return self._close("refuse_recording_close", "declined_recording")
        # unclear, off topic, or neither yes nor no
        if not self.repeated:
            self.repeated = True
            return self._say(self._fill(self.lines["repeat"], question=self.current.text), "repeat")
        if self.llm_failed or self.phase1_llm_failed:
            # An earlier reply could not be read properly, so the doubt is ours, not theirs.
            return self._close("technical_close", "technical_error")
        if self.phase1_step == "availability":
            return self._close("reschedule_close", "rescheduled")
        return self._close("refuse_recording_close", "declined_recording")

    # ------------------------------------------------------------------ phases 2 to 6

    def _open_turn(self, text: str, a: TurnAnalysis) -> Move:
        if self.awaiting == "distress_check":
            self.awaiting = None
            if a.label == "wants_to_stop" or a.agrees is False:
                return self._close("stop_close", "stopped")
            return self._say("Okay. " + self.current.text, "repeat")
        if a.label == "wants_to_stop":
            return self._close("stop_close", "stopped")
        if a.label == "wants_reschedule":
            return self._close("reschedule_close", "rescheduled")
        if a.distressed and not self.distress_checked:
            self.distress_checked = True
            self.awaiting = "distress_check"
            return self._say(self.lines["distress"], "distress_check")
        if a.label == "question_to_agent" and len(text.split()) > ANSWER_NOT_QUESTION_WORDS:
            # A long reply to an open question is an answer, even if it contains a question mark.
            a = a.model_copy(update={"label": "complete"})
        if a.label == "question_to_agent":
            return self._answer_agent_question(a)
        if self.current.kind == "confirm":
            return self._after_confirm(a)
        if self.phase == 2 and a.label in ("off_topic", "unclear") and self._stated_facts(a):
            # Answered a different logistics question than the one asked: accept it, and ask the
            # skipped one again later (once).
            if not self._already_known(self.current) and self.current.target not in self.requeued:
                self.requeued.add(self.current.target)
                self.queue.append(self.current)
            return self._advance(self._ack(a))
        if a.label == "off_topic" or (a.manipulation and a.label not in ("complete", "partial")):
            if not self.redirected:
                self.redirected = True
                return self._say(
                    self._fill(self.lines["redirect"], question=self.current.text), "redirect"
                )
            return self._advance(self._ack(a))
        if a.label == "unclear":
            if a.language != "english":
                self.non_english_unclear += 1
                if self.non_english_unclear >= 2 and "language_breakdown" not in self.flags:
                    self.flags.append("language_breakdown")
            if not self.repeated:
                self.repeated = True
                return self._say(
                    self._fill(self.lines["repeat"], question=self.current.text), "repeat"
                )
            return self._advance(self._ack(a))
        if len(text.split()) > LONG_ANSWER_WORDS:
            self.pending_follow_ups = []
            # The long-answer line is said once; after that a short thanks, so it never sounds canned.
            if self.long_answer_said:
                return self._advance("Thanks.")
            self.long_answer_said = True
            return self._advance(self.lines["long_answer"])
        if self._can_follow_up():
            if a.label == "partial":
                return self._follow_up(self._ack(a), self._llm_follow_up(a))
            if self.pending_follow_ups:
                return self._follow_up(self._ack(a), None)
        return self._advance(self._ack(a))

    def _can_follow_up(self) -> bool:
        limit = self.role.max_follow_ups.get(self.phase, self.role.max_follow_ups["default"])
        return self.follow_ups_used < limit and not self._phase_over()

    def _follow_up(self, ack: str, llm_text: str | None) -> Move:
        if llm_text:
            text = llm_text
        elif self.pending_follow_ups:
            text = self.pending_follow_ups.pop(0)
        else:
            text = "Could you tell me a bit more about that?"
        self.follow_ups_used += 1
        self.redirected = self.repeated = False
        return self._say(f"{ack} {text}", "follow_up")

    def _llm_follow_up(self, a: TurnAnalysis) -> str | None:
        if (
            a.follow_up
            and a.follow_up.count("?") == 1
            and check_line(a.follow_up, self._allowed()) is None
        ):
            return a.follow_up.strip()
        return None

    # ------------------------------------------------------------------ logistics confirmation

    def _logistics_summary(self) -> str | None:
        f, parts = self.facts, []
        if f.location:
            parts.append(f"you're based in {speak_numbers(f.location)}")
        if f.hybrid_ok is not None:
            parts.append(
                "the hybrid schedule works for you"
                if f.hybrid_ok
                else "the hybrid schedule doesn't work for you"
            )
        if f.notice_days is not None:
            parts.append(f"your notice period is {number_words(f.notice_days)} days")
        if f.expected_ctc_lpa is not None:
            parts.append(f"you're expecting {amount_words(f.expected_ctc_lpa)} lakh a year")
        if f.joining_in_days is not None:
            parts.append(f"you could join in about {number_words(f.joining_in_days)} days")
        if not parts:
            return None
        return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]

    def _after_confirm(self, a: TurnAnalysis) -> Move:
        if a.agrees is False and self._can_follow_up() and not self._stated_facts(a):
            self.follow_ups_used += 1
            self.current = Question("confirm_fix", "What should I correct?", kind="open")
            return self._say("Sorry about that. What should I correct?", "follow_up")
        return self._advance("Thank you." if a.agrees is not False else "Thanks, I've noted that.")

    # ------------------------------------------------------------------ questions from the candidate

    def _answer_agent_question(self, a: TurnAnalysis) -> Move:
        self.answers_in_row += 1
        if self.answers_in_row > MAX_ANSWERS_IN_A_ROW and self.phase > 1:
            self.answers_in_row = 0
            return self._advance(self.lines["hr_follow_up"])
        topic = a.topic or "other"
        if topic == "repeat":
            return self._say(self.current.text, "repeat")
        if topic == "is_human":
            reply = self.lines["is_human"]
        elif topic == "how_did_i_do":
            reply = self.lines["how_did_i_do"]
        elif self._supported_answer(a.answer):
            reply = a.answer.strip()
        else:
            reply = self.lines["hr_follow_up"]
        return self._say(f"{reply} {self.current.text}", "answer")

    def _approved_text(self) -> str:
        r = self.role
        return " ".join(
            [
                *r.company.approved_facts,
                r.company.name,
                r.title,
                r.experience_label,
                r.next_round_message,
                r.response_time,
            ]
        )

    def _supported_answer(self, answer: str) -> bool:
        """An answer to the candidate may only restate approved facts."""
        if (
            not answer.strip()
            or "?" in answer
            or check_line(answer, self._approved_text(), max_words=30)
        ):
            return False
        approved = self._approved_text().lower()
        stop = {
            "that",
            "this",
            "with",
            "from",
            "have",
            "will",
            "your",
            "about",
            "they",
            "there",
            "their",
            "would",
            "which",
            "what",
            "role",
            "team",
            "people",
        }
        words = [w for w in re.findall(r"[a-z]{4,}", answer.lower()) if w not in stop]
        if not words:
            return False
        return sum(w in approved for w in words) / len(words) >= 0.7

    # ------------------------------------------------------------------ moving on

    def _advance(self, lead: str) -> Move:
        """Next question in this phase, or the next phase, or the closing."""
        self.pending_follow_ups = []
        if self.phase == 2:
            self.queue = [q for q in self.queue if not self._already_known(q)]
        if self.queue and not self._phase_over():
            return self._ask(self.queue.pop(0), "ask", lead=lead)
        if self.phase == 2 and not self.confirmed_logistics:
            self.confirmed_logistics = True
            summary = self._logistics_summary()
            if summary:
                q = Question(
                    "logistics_confirm",
                    self._fill(self.lines["confirm_logistics"], summary=summary),
                    kind="confirm",
                )
                return self._ask(q, "confirm", lead=lead)
        return self._next_phase(lead)

    def _next_phase(self, lead: str = "") -> Move:
        if self.phase == 6:
            return self._close("closing", "completed", lead=lead)
        self.phase += 1
        self.phase_started_s = self.elapsed_s
        self.follow_ups_used = 0
        self.asked_in_phase = 0
        self.queue = self._questions_for(self.phase)
        self.phase_allowance_s = self._allowance(self.phase)
        intro = self.script.phase_intros[self.phase]
        # The phase intro replaces a generic acknowledgement such as "Thank you."
        return self._ask(self.queue.pop(0), "ask", lead=intro)

    def _allowance(self, phase: int) -> float:
        """Shrink this phase in proportion when the call is running late."""
        budget = self.role.phases[phase].budget_s
        rest = sum(p.budget_s for n, p in self.role.phases.items() if n >= phase)
        remaining = self.total_budget_s - self.elapsed_s
        if self.elapsed_s > self.total_budget_s + HARD_LIMIT_EXTRA_S:
            return 0.0
        return (
            max(MIN_PHASE_S, budget * min(1.0, remaining / rest)) if remaining > 0 else MIN_PHASE_S
        )

    def _phase_over(self) -> bool:
        # Logistics questions are short and HR needs every answer, so phase 2 never ends early.
        if self.phase == 2:
            return False
        return self.elapsed_s - self.phase_started_s >= self.phase_allowance_s

    def _questions_for(self, phase: int) -> list[Question]:
        if phase == 2:
            return [Question(q["target"], q["text"]) for q in self.plan.get("logistics", [])] or [
                Question("H05", "What is your official notice period?")
            ]
        if phase == 3:
            proj = self.plan.get("main_project")
            qs = (
                proj["questions"]
                if proj
                else self.plan.get("technical_fallback")
                or [
                    {"target": "C01", "text": self.role.technical_fallback.main},
                    *(
                        {"target": "C04", "text": t}
                        for t in self.role.technical_fallback.follow_ups
                    ),
                ]
            )
            main, *rest = qs
            return [
                Question(
                    main["target"],
                    speak_numbers(main["text"]),
                    [speak_numbers(q["text"]) for q in rest],
                )
            ]
        return [Question(q.target, q.text) for q in self.script.questions[phase]]

    # ------------------------------------------------------------------ helpers

    def _ask(self, q: Question, action: str, lead: str = "") -> Move:
        self.current = q
        self.pending_follow_ups = list(q.follow_ups)
        self.redirected = self.repeated = False
        if self.phase > 1:
            self.asked_in_phase += 1
            self.asked_targets.append(q.target)
        return self._say(f"{lead} {q.text}".strip(), action)

    def _say(
        self, text: str, action: str, *, end: bool = False, outcome: Outcome | None = None
    ) -> Move:
        if action in REASK_ACTIONS and self.phase > 1:
            # Never say the same question more than MAX_ASKS times, whatever the reason.
            if self.times_asked >= MAX_ASKS:
                return self._advance("Thanks. Let's move on.")
            self.times_asked += 1
        elif action in ("ask", "confirm", "follow_up"):
            self.times_asked = 1
        text = re.sub(r"\s+", " ", text).strip()
        self.transcript_text += "\n" + text
        return Move(text=text, action=action, phase=self.phase, end=end, outcome=outcome)

    def _close(self, line: str, outcome: Outcome, lead: str = "") -> Move:
        self.ended, self.outcome = True, outcome
        # `lead` (an acknowledgement) is dropped: every closing line already thanks the candidate.
        return self._say(self._fill(self.lines[line]), "close", end=True, outcome=outcome)

    def _ack(self, a: TurnAnalysis) -> str:
        return a.ack.strip() if a.ack and check_ack(a.ack) is None else "Thank you."

    def _allowed(self) -> str:
        return self._approved_text() + "\n" + self.transcript_text

    @staticmethod
    def _stated_facts(a: TurnAnalysis) -> bool:
        return any(v is not None for v in a.facts.model_dump().values())

    def _already_known(self, q: Question) -> bool:
        name = FACT_FOR_TARGET.get(q.target)
        return name is not None and getattr(self.facts, name) is not None

    def _merge_facts(self, new: Facts) -> None:
        updates = {k: v for k, v in new.model_dump().items() if v is not None}
        if updates:
            self.facts = self.facts.model_copy(update=updates)

    def _fill(self, template: str, **extra: str) -> str:
        r = self.role
        return template.format(
            first_name=self.first_name, company=r.company.name, title=r.title,
            next_round=r.next_round_message, response_time=r.response_time, **extra,
        )  # fmt: skip

    def _guard_open(self) -> None:
        if self.ended:
            raise RuntimeError("the interview has already ended")
