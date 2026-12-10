"""An interview session saves every turn and sets the application status from the outcome."""

import pytest

from core.interview.analysis import TurnAnalysis
from core.interview.session import InterviewSession
from core.llm import FakeLLM, LLMError
from core.models import (
    Application,
    ApplicationStatus,
    Call,
    Candidate,
    QuestionPlan,
    Role,
    TranscriptTurn,
)
from core.roles import load_role
from core.store import JsonStore

ROLE = load_role("ai_engineer").config


@pytest.fixture
def setup(tmp_path):
    store = JsonStore(tmp_path)
    role = store.insert(Role(config_key="ai_engineer", title="AI Engineer"))
    cand = store.insert(
        Candidate(name="Riya Kapoor", email="r@example.com", phone="9876543210", location="Nagpur")
    )
    app = store.insert(
        Application(candidate_id=cand.id, role_id=role.id, status=ApplicationStatus.READY)
    )
    store.insert(
        QuestionPlan(
            application_id=app.id,
            plan={"main_project": None, "logistics": []},
            model="fake",
            prompt_version="x",
        )
    )
    return store, app


def scripted(*labels):
    queue = list(labels)

    def respond(schema, system, prompt):
        item = queue.pop(0) if queue else {"label": "complete", "agrees": True}
        if isinstance(item, Exception):
            raise item
        return item

    return FakeLLM(respond)


def run(store, app, llm, replies):
    s = InterviewSession.for_application(store, app.id, llm, "fake")
    m = s.start()
    for r in replies:
        if m.end:
            break
        m = s.reply(r)
    while not m.end:
        m = s.reply("An answer about my work and what I changed.")
    return s, m


def test_completed_interview_is_saved_and_moves_to_scoring(setup):
    store, app = setup
    s, m = run(store, app, scripted(), ["yes", "yes"])
    assert m.outcome == "completed"
    call = store.list(Call, application_id=app.id)[0]
    turns = sorted(store.list(TranscriptTurn, call_id=call.id), key=lambda t: t.index)
    assert [t.index for t in turns] == list(range(len(turns)))
    assert turns[0].speaker == "agent" and "Riya" in turns[0].text
    assert {t.phase for t in turns} == {1, 2, 3, 4, 5, 6}
    assert all(t.started_ms <= t.ended_ms for t in turns)
    assert call.recording_consent_at and call.end_reason == "completed" and call.channel == "text"
    assert store.get(Application, app.id).status == ApplicationStatus.SCORING


@pytest.mark.parametrize(
    "first, second, status",
    [
        ({"label": "wants_reschedule", "agrees": False}, None, ApplicationStatus.RESCHEDULED),
        (
            {"label": "complete", "agrees": True},
            {"label": "complete", "agrees": False},
            ApplicationStatus.DECLINED,
        ),
    ],
)
def test_early_exits_set_the_right_status(setup, first, second, status):
    store, app = setup
    s, m = run(store, app, scripted(*(x for x in (first, second) if x)), ["busy", "no"])
    saved = store.get(Application, app.id)
    assert saved.status == status and saved.status_reason
    call = store.list(Call, application_id=app.id)[0]
    assert call.recording_consent_at is None  # no consent, no recording


def test_llm_failure_mid_call_is_safe(setup):
    store, app = setup
    llm = scripted(
        {"label": "complete", "agrees": True},
        {"label": "complete", "agrees": True},
        LLMError("down"),
        LLMError("down"),
    )
    s, m = run(store, app, llm, ["yes", "yes", "Nagpur", "thirty days"])
    assert "llm_error" in s.ctl.flags and m.outcome == "completed"


def test_empty_reply_never_calls_the_llm():
    llm = scripted()
    s = InterviewSession(ROLE, None, "Riya", llm, "fake")
    s.start()
    s.reply("   ")
    assert llm.calls == [] and s.analyses == [TurnAnalysis(label="unclear")]


def test_llm_outage_during_consent_is_never_read_as_a_refusal(setup):
    """Found by the simulator: a candidate said yes twice while the LLM was down."""
    store, app = setup
    down = LLMError("503 UNAVAILABLE")
    s, m = run(
        store,
        app,
        scripted({"label": "complete", "agrees": True}, down, down, down),
        ["Yes, go ahead.", "That is fine.", "Yes."],
    )
    assert s.ctl.recording_consent and s.ctl.outcome == "completed"


def test_llm_outage_with_no_clear_answer_ends_as_a_technical_problem(setup):
    store, app = setup
    down = LLMError("503 UNAVAILABLE")
    s, m = run(
        store,
        app,
        scripted({"label": "complete", "agrees": True}, down, down),
        ["Yes.", "Hmm.", "Uh."],
    )
    assert m.outcome == "technical_error"
    saved = store.get(Application, app.id)
    assert saved.status == ApplicationStatus.INCOMPLETE and "technical" in saved.status_reason


def test_fallback_reader():
    from core.interview.fallback import fallback_analysis as f

    assert f("That is fine.", "yes_no").agrees is True
    assert f("Haan, theek hai.", "yes_no").agrees is True
    assert f("No, I don't want that.", "yes_no").agrees is False
    assert f("I'm driving, call me later.", "yes_no").label == "wants_reschedule"
    assert f("I built a chatbot for HR policies.", "open").label == "complete"
    assert f("Hmm.", "open").label == "unclear"
    # Found in the outage check: short normal answers were treated as unclear.
    assert f("Around eighteen lakh.", "open").label == "complete"
    assert f("Thirty days.", "open").label == "complete"
    assert f("What?", "open").label == "unclear"
    # Found by the simulator: a long yes that mentions "later" was read as "call me later".
    long_yes = "Yes, that is exactly right. I can share the documents later if the team needs them."
    assert f(long_yes, "confirm").agrees is True
    assert (
        f(
            "I'd be happy to explain more later, but I built the retrieval layer myself.", "open"
        ).label
        == "complete"
    )


def test_outage_on_the_first_reply_is_not_turned_into_a_reschedule(setup):
    """Found by the simulator: the LLM was down for the first reply only, the keyword reader
    could not tell, and a confused "Oh, sorry" on the repeat ended the call as rescheduled."""
    store, app = setup
    down = LLMError("503 UNAVAILABLE")
    s, m = run(
        store,
        app,
        scripted(down, {"label": "unclear"}),
        ["Is this about the job... wait, which role? Hmm.", "Oh, sorry"],
    )
    assert m.outcome == "technical_error"


def test_fallback_reader_does_not_hear_no_in_no_problem():
    from core.interview.fallback import fallback_analysis as f

    reply = "Haan, yes, perfect time. Aap record kar lo, no problem at all. I am ready!"
    assert f(reply, "yes_no").agrees is True
    assert f("Sure, no worries.", "yes_no").agrees is True
    assert f("No, not now.", "yes_no").agrees is False


# --------------------------------------------------------------------------- Phase 5


def test_rescheduled_candidate_can_start_again_from_the_link(setup):
    store, app = setup
    app.status = ApplicationStatus.RESCHEDULED
    store.update(app)
    s = InterviewSession.for_application(store, app.id, scripted(), "fake", "browser", room="r1")
    s.start()
    assert store.get(Application, app.id).status == ApplicationStatus.IN_CALL
    assert s.call.room == "r1" and s.call.heartbeat_at is not None


def test_welcome_back_repeats_the_open_question_without_moving_on(setup):
    store, app = setup
    s = InterviewSession.for_application(store, app.id, scripted(), "fake", "browser")
    s.start()
    s.reply("yes")
    s.reply("yes")
    phase, question = s.ctl.phase, s.ctl.current.text
    m = s.welcome_back()
    assert m.text.startswith("Welcome back") and question in m.text
    assert s.ctl.phase == phase and s.ctl.current.text == question
    turns = sorted(store.list(TranscriptTurn, call_id=s.call.id), key=lambda t: t.index)
    assert turns[-1].text == m.text and turns[-1].speaker == "agent"


def test_time_limit_closes_politely_as_incomplete(setup):
    store, app = setup
    s = InterviewSession.for_application(store, app.id, scripted(), "fake", "browser")
    s.start()
    m = s.time_limit()
    assert m.end and m.outcome == "time_limit"
    assert store.get(Application, app.id).status == ApplicationStatus.INCOMPLETE
    assert s.time_limit() is None  # already over: nothing more to say


def test_recording_details_are_saved_on_the_call(setup):
    store, app = setup
    s = InterviewSession.for_application(store, app.id, scripted(), "fake", "browser")
    s.start()
    s.heartbeat()
    s.recording_saved("recordings/x.wav", 41000)
    call = store.get(Call, s.call.id)
    assert call.recording_file == "recordings/x.wav" and call.recording_offset_ms == 41000


def test_voice_turns_keep_real_speech_times(setup):
    store, app = setup
    s = InterviewSession.for_application(store, app.id, scripted(), "fake", "browser")
    s.start()
    s.reply("yes", span_ms=(4200, 4900))
    turn = next(t for t in store.list(TranscriptTurn, call_id=s.call.id) if t.text == "yes")
    assert (turn.started_ms, turn.ended_ms) == (4200, 4900)
    s.reply("yes")  # consent: saved on the call at once
    assert store.get(Call, s.call.id).recording_consent_at is not None


def test_spoken_times_replace_estimates(setup):
    store, app = setup
    s = InterviewSession.for_application(store, app.id, scripted(), "fake", "browser")
    s.start()
    s.set_turn_times(0, 300, 9100)
    first = store.list(TranscriptTurn, call_id=s.call.id, index=0)[0]
    assert (first.started_ms, first.ended_ms) == (300, 9100)
    s.set_turn_times(0, 500, 100)  # nonsense is ignored
    assert store.list(TranscriptTurn, call_id=s.call.id, index=0)[0].started_ms == 300


def test_names_typed_in_capitals_are_said_as_words():
    from core.interview.session import spoken_first_name

    assert spoken_first_name("ANANYA") == "Ananya"
    assert spoken_first_name("ANANYA RAO") == "Ananya"
    assert spoken_first_name("riya kapoor") == "Riya"
    assert spoken_first_name("ANNE-MARIE D'SOUZA") == "Anne-Marie"
    assert spoken_first_name("DeShawn Mehta") == "DeShawn"
    assert spoken_first_name("Meera Iyer") == "Meera"
