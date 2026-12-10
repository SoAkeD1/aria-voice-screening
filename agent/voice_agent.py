"""Aria's voice worker (LiveKit Agents 1.9.1).

The worker only moves words: speech-to-text gives the candidate's turn, `InterviewSession`
(the same brain the text chat and simulator use) decides the reply, and text-to-speech says it.
No interview logic lives here, and LiveKit's own LLM step is not used: every reply comes from
`on_user_turn_completed`, which speaks the controller's line and stops the default response.

Phase 5 safety: a heartbeat in the call record, a 12-minute hard limit, rejoin within 10
minutes into the same room and phase, recording only after the spoken yes, and a polite close
when a provider fails for good.

Run (from WSL Ubuntu on this PC; Windows Smart App Control blocks one LiveKit DLL):
    wsl -d Ubuntu -- bash -lc 'cd /mnt/c/Users/shrim/GDG && $HOME/aria-venv/bin/python -m agent.voice_agent start'
"""

import asyncio
import contextlib
import json
import logging
import os
import time
from pathlib import Path

from livekit import agents, rtc
from livekit.agents import (
    NOT_GIVEN,
    Agent,
    AgentServer,
    AgentSession,
    JobContext,
    StopResponse,
    TurnHandlingOptions,
    inference,
    room_io,
)

from core.calls import CALL_LIMIT_S, REJOIN_WINDOW_S
from core.config import get_settings
from core.interview.controller import Move
from core.interview.session import InterviewSession
from core.llm import get_llm
from core.recording import RATE as REC_RATE
from core.recording import StereoRecorder
from core.store import get_store
from core.voice import HOLD_S, SilencePlan, keyterms, sounds_unfinished

log = logging.getLogger("aria.voice")
settings = get_settings()
# The LiveKit worker and Inference read these from the environment; our settings come from .env.
for _name, _value in (
    ("LIVEKIT_URL", settings.livekit_url),
    ("LIVEKIT_API_KEY", settings.livekit_api_key),
    ("LIVEKIT_API_SECRET", settings.livekit_api_secret),
):
    if _value:
        os.environ.setdefault(_name, _value)


class LatencyLog:
    """One JSON line per candidate turn, in data/latency/<call>.jsonl."""

    def __init__(self, name: str):
        folder = Path(settings.data_dir) / "latency"
        folder.mkdir(parents=True, exist_ok=True)
        self.path = folder / f"{name}.jsonl"

    def write(self, row: dict) -> None:
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")
        log.info("latency %s", row)


def same_text(a: str, b: str) -> bool:
    return " ".join(a.lower().split()) == " ".join(b.lower().split())


class AriaAgent(Agent):
    def __init__(self, interview: InterviewSession, ctx: JobContext, latency: LatencyLog):
        # Instructions are required by the Agent class but unused: no LLM is attached.
        super().__init__(instructions="Unused. Replies come from the interview controller.")
        self.interview = interview
        self.ctx = ctx
        self.latency = latency
        self.lock = asyncio.Lock()  # the interview object is not safe for parallel turns
        self.started_at = time.monotonic()
        self.silence_task: asyncio.Task | None = None
        self.ended = False
        # Latency bookkeeping for the current turn.
        self.user_stopped_at: float | None = None
        self.user_started_at: float | None = None
        self.started_wall = time.time()  # call clock for transcript timestamps
        self.speech_started_at: float | None = None  # when Aria's current line began playing
        self.pending: dict | None = None
        # Early reading: final transcript pieces of the turn in progress, and one Gemini read
        # started on them before the turn detector decides the turn is over.
        self.finals: list[str] = []
        self.early: tuple[str, str, asyncio.Future] | None = None  # (text, question, future)
        self.early_reads = 0
        # Phase 5: call safety and recording.
        self.background: list[asyncio.Task] = []
        self.drop_timer: asyncio.Task | None = None
        self.recorder: StereoRecorder | None = None
        self.rec_started: float | None = None  # monotonic time of the first recorded sample
        self.rec_tasks: list[asyncio.Task] = []
        self.candidate_identity = ""
        # An answer that stopped mid-sentence is held briefly; if the candidate goes on, the
        # two parts become one answer.
        self.held_text = ""
        self.resumed = asyncio.Event()

    # ------------------------------------------------------------------ turns

    async def on_enter(self) -> None:
        async with self.lock:
            try:
                move = await asyncio.to_thread(self.interview.start)
            except Exception:  # never leave the candidate in silence
                log.exception("could not start the interview")
                move = self.technical_close()
        self.speak(move)
        self.background += [
            asyncio.create_task(self.heartbeat_loop()),
            asyncio.create_task(self.time_limit()),
        ]

    async def on_user_turn_completed(self, turn_ctx, new_message) -> None:
        text = (new_message.text_content or "").strip()
        if not text or self.ended:
            raise StopResponse()
        self.cancel_silence()
        if self.held_text:
            text, self.held_text = f"{self.held_text} {text}", ""
        current = self.interview.ctl.current
        open_question = current is not None and current.kind == "open"
        if sounds_unfinished(text, open_question):
            self.resumed.clear()
            try:
                await asyncio.wait_for(self.resumed.wait(), HOLD_S)
                self.held_text = text  # they carried on: wait for the rest
                raise StopResponse()
            except TimeoutError:
                pass  # they really stopped: reply to what they said
        turn_at = time.time()
        row: dict = {"text_words": len(text.split())}
        metrics = getattr(new_message, "metrics", None) or {}
        if "transcription_delay" in metrics:
            row["transcript_s"] = round(metrics["transcription_delay"], 3)
        if self.user_stopped_at is not None:
            row["end_of_turn_s"] = round(turn_at - self.user_stopped_at, 3)
        early, self.early, self.finals, self.early_reads = self.early, None, [], 0
        span = self.span_ms()
        self.user_started_at = None
        async with self.lock:
            self.interview.set_elapsed(time.monotonic() - self.started_at)
            t0 = time.perf_counter()
            try:
                result = None
                question = self.interview.ctl.current.text if self.interview.ctl.current else ""
                if early and same_text(early[0], text) and early[1] == question:
                    result = await early[2]
                    row["early_read"] = True
                move = await asyncio.to_thread(self.interview.reply, text, result, span)
            except Exception:  # never leave the candidate in silence
                log.exception("interview turn failed")
                move = self.technical_close()
            row["brain_s"] = round(time.perf_counter() - t0, 3)
        self.pending = row | {"eos_at": self.user_stopped_at}
        self.speak(move)
        if self.interview.ctl.recording_consent and self.recorder is None and not move.end:
            self.start_recording()
        raise StopResponse()  # the reply is already queued; skip LiveKit's LLM step

    def speak(self, move: Move) -> None:
        if self.pending is not None:
            self.pending["said_at"] = time.time()
        handle = self.session.say(move.text)
        if move.end:
            self.ended = True
        else:
            self.set_endpointing()
        turn_index = len(self.interview.history) - 1  # the line just recorded for this move
        asyncio.create_task(self.after_speech(handle, move, turn_index))

    def set_endpointing(self) -> None:
        """Short wait after yes/no questions, longer after open ones."""
        current = self.interview.ctl.current
        open_question = current is not None and current.kind == "open"
        min_delay = (
            settings.endpoint_open_min_delay if open_question else settings.endpoint_min_delay
        )
        self.session.update_options(
            endpointing_opts={"min_delay": min_delay, "max_delay": settings.endpoint_max_delay}
        )

    def call_ms(self, wall: float) -> int:
        return int((wall - self.started_wall) * 1000)

    async def after_speech(self, handle, move: Move, turn_index: int) -> None:
        self.speech_started_at = None
        await handle.wait_for_playout()
        if self.speech_started_at is not None:  # real times, for quote-to-audio
            start, end = self.call_ms(self.speech_started_at), self.call_ms(time.time())
            with contextlib.suppress(Exception):
                await asyncio.to_thread(self.interview.set_turn_times, turn_index, start, end)
        if move.end:
            await asyncio.sleep(0.5)
            await self.hang_up(move.outcome or "ended")
        elif not handle.interrupted:
            self.start_silence()

    def technical_close(self) -> Move:
        move = self.interview.technical_failure()
        if move is None:  # already closed: just say goodbye again
            ctl = self.interview.ctl
            move = Move(text=ctl.lines["technical_close"], action="close", phase=ctl.phase,
                        end=True, outcome="technical_error")  # fmt: skip
        return move

    async def on_shutdown(self, reason: str = "") -> None:
        """The room closed (candidate left, network drop, worker stopping). An interview that
        did not reach its end is saved as a technical problem, never left 'in call'."""
        for task in [*self.background, *self.rec_tasks]:
            task.cancel()
        if not self.interview.ctl.ended:
            log.warning("call closed before the interview ended (%s)", reason)
            with contextlib.suppress(Exception):
                await asyncio.to_thread(self.interview.technical_failure)
        await self.save_recording()

    async def hang_up(self, reason: str) -> None:
        log.info("call ended: %s", reason)
        with contextlib.suppress(Exception):
            await self.ctx.delete_room()
        self.ctx.shutdown(reason=reason)

    def on_transcribed(self, ev) -> None:
        """A final transcript piece arrived: start reading it now, while the turn detector is
        still deciding. If the turn ends with different text, the early read is ignored."""
        if not ev.is_final or self.ended or not ev.transcript.strip():
            return
        self.finals.append(ev.transcript.strip())
        if self.early_reads >= 3:  # long answers: do not spend quota on every piece
            return
        text = " ".join(self.finals)
        ctl = self.interview.ctl
        if ctl.ended or ctl.current is None:
            return
        self.early_reads += 1
        future = asyncio.ensure_future(asyncio.to_thread(self.interview.analyse, text))
        self.early = (text, ctl.current.text, future)

    # ------------------------------------------------------------------ silence

    def cancel_silence(self) -> None:
        if self.silence_task and not self.silence_task.done():
            self.silence_task.cancel()
        self.silence_task = None

    def start_silence(self) -> None:
        self.cancel_silence()
        if self.drop_timer is not None:  # candidate is away: the rejoin wait applies instead
            return
        self.silence_task = asyncio.create_task(self.silence_steps(SilencePlan()))

    async def silence_steps(self, plan: SilencePlan) -> None:
        """Gentle check, then the controller's repeat, then its move-on-or-close."""
        start = time.monotonic()
        try:
            for at, step in plan.steps():
                await asyncio.sleep(max(0.0, at - (time.monotonic() - start)))
                if self.ended:
                    return
                if step == "gentle":
                    handle = self.session.say(self.interview.ctl.lines["silence_gentle"])
                    await handle.wait_for_playout()
                    continue
                async with self.lock:
                    self.interview.set_elapsed(time.monotonic() - self.started_at)
                    move = await asyncio.to_thread(self.interview.silence, 0.0)
                handle = self.session.say(move.text)
                if move.end:
                    self.ended = True
                    await handle.wait_for_playout()
                    await asyncio.sleep(0.5)
                    await self.hang_up(move.outcome or "no_response")
                    return
                await handle.wait_for_playout()
                if move.action != "repeat":  # moved on to a new question: start over
                    self.silence_task = None
                    self.start_silence()
                    return
        except asyncio.CancelledError:
            pass

    # ------------------------------------------------------------------ call safety

    async def heartbeat_loop(self) -> None:
        """Proves the worker is alive. If it stops, the job worker closes the call cleanly."""
        while not self.ended:
            with contextlib.suppress(Exception):
                await asyncio.to_thread(self.interview.heartbeat)
            await asyncio.sleep(10)

    async def time_limit(self) -> None:
        """Hard limit: close politely 20 s before 12 minutes, whatever the phase."""
        await asyncio.sleep(CALL_LIMIT_S - 20)
        if self.ended:
            return
        self.cancel_silence()
        async with self.lock:
            move = await asyncio.to_thread(self.interview.time_limit)
        if move:
            self.speak(move)

    def on_participant_disconnected(self, participant: rtc.RemoteParticipant) -> None:
        if participant.identity != self.candidate_identity or self.ended:
            return
        log.info("candidate disconnected; waiting up to %d s for a rejoin", REJOIN_WINDOW_S)
        self.cancel_silence()
        self.drop_timer = asyncio.create_task(self.wait_for_rejoin())

    def on_participant_connected(self, participant: rtc.RemoteParticipant) -> None:
        if participant.identity != self.candidate_identity or self.drop_timer is None:
            return
        self.drop_timer.cancel()
        self.drop_timer = None
        log.info("candidate rejoined")
        asyncio.create_task(self.welcome_back())

    async def welcome_back(self) -> None:
        await asyncio.sleep(1.5)  # let audio connect before speaking
        if self.ended:
            return
        async with self.lock:
            move = await asyncio.to_thread(self.interview.welcome_back)
        self.speak(move)

    async def wait_for_rejoin(self) -> None:
        try:
            await asyncio.sleep(REJOIN_WINDOW_S)
        except asyncio.CancelledError:
            return
        if not self.ended:
            log.info("candidate did not rejoin in time")
            self.ended = True
            async with self.lock:
                with contextlib.suppress(Exception):
                    await asyncio.to_thread(self.interview.technical_failure)
            await self.hang_up("dropped")

    def on_session_error(self, ev) -> None:
        """A provider failed even after its own retries and fallback: apologise, save, end."""
        error = getattr(ev, "error", None)
        if error is None or getattr(error, "recoverable", True) or self.ended:
            return
        log.error("unrecoverable provider error: %s", error)
        self.cancel_silence()

        async def close() -> None:
            async with self.lock:
                move = await asyncio.to_thread(self.technical_close)
            self.speak(move)

        asyncio.create_task(close())

    # ------------------------------------------------------------------ recording

    def start_recording(self) -> None:
        """Called right after the spoken yes. Nothing was recorded before this moment."""
        self.recorder = StereoRecorder()
        self.rec_started = time.monotonic()
        log.info("recording started after consent")
        participant = self.ctx.room.remote_participants.get(self.candidate_identity)
        if participant is None:
            return
        for publication in participant.track_publications.values():
            if publication.kind == rtc.TrackKind.KIND_AUDIO and publication.track:
                self.rec_tasks.append(asyncio.create_task(self.record_track(publication.track)))

    def on_track_subscribed(self, track, publication, participant) -> None:
        """After a rejoin the candidate's audio is a new track: keep recording it."""
        if (
            self.recorder is not None
            and participant.identity == self.candidate_identity
            and track.kind == rtc.TrackKind.KIND_AUDIO
        ):
            self.rec_tasks.append(asyncio.create_task(self.record_track(track)))

    async def record_track(self, track: rtc.Track) -> None:
        stream = rtc.AudioStream.from_track(track=track, sample_rate=REC_RATE, num_channels=1)
        try:
            async for event in stream:
                if self.recorder is None or self.rec_started is None:
                    break
                self.recorder.add_candidate(
                    bytes(event.frame.data), time.monotonic() - self.rec_started
                )
        finally:
            await stream.aclose()

    async def tts_node(self, text, model_settings):
        """Aria's audio, passed through unchanged; copied into the recording once it runs."""
        resampler: rtc.AudioResampler | None = None
        if self.recorder is not None and self.rec_started is not None:
            self.recorder.new_aria_utterance(time.monotonic() - self.rec_started)
        async for frame in Agent.default.tts_node(self, text, model_settings):
            if self.recorder is not None and self.rec_started is not None:
                if resampler is None:
                    resampler = rtc.AudioResampler(frame.sample_rate, REC_RATE, num_channels=1)
                at = time.monotonic() - self.rec_started
                for out in resampler.push(frame):
                    self.recorder.add_aria(bytes(out.data), at)
            yield frame

    async def save_recording(self) -> None:
        if self.recorder is None or self.rec_started is None or self.interview.call is None:
            return
        recorder, self.recorder = self.recorder, None
        rel = f"recordings/{self.interview.call.id}.wav"
        path = Path(settings.data_dir) / rel
        offset_ms = int((self.rec_started - self.started_at) * 1000)
        seconds = await asyncio.to_thread(recorder.save, path)
        await asyncio.to_thread(self.interview.recording_saved, rel, offset_ms)
        log.info("recording saved (%.0f s)", seconds)

    # ------------------------------------------------------------------ events

    def span_ms(self) -> tuple[int, int] | None:
        """When the candidate started and stopped speaking this turn, in ms from call start."""
        if self.user_started_at is None or self.user_stopped_at is None:
            return None
        return (
            int((self.user_started_at - self.started_wall) * 1000),
            int((self.user_stopped_at - self.started_wall) * 1000),
        )

    def on_user_state(self, ev) -> None:
        if ev.new_state == "speaking":
            self.cancel_silence()
            if self.user_started_at is None:  # first speech of this turn
                self.user_started_at = ev.created_at
            self.resumed.set()
        elif ev.old_state == "speaking":
            self.user_stopped_at = getattr(ev, "speech_timestamp", None) or ev.created_at

    def on_agent_state(self, ev) -> None:
        if ev.new_state == "speaking" and self.speech_started_at is None:
            self.speech_started_at = ev.created_at
        if ev.new_state != "speaking" or self.pending is None:
            return
        row, self.pending = self.pending, None
        heard_at = ev.created_at
        if row.get("said_at"):
            row["tts_first_audio_s"] = round(heard_at - row.pop("said_at"), 3)
        eos = row.pop("eos_at", None)
        if eos:
            row["reply_s"] = round(heard_at - eos, 3)
        row["phase"] = self.interview.ctl.phase
        self.latency.write(row)


def build_session(interview: InterviewSession) -> AgentSession:
    ctl = interview.ctl
    terms = keyterms(ctl.role.must_have_skills, ctl.plan, ctl.first_name)
    stt_extra = {"keyterm": terms} if settings.stt_model.startswith("deepgram/nova-3") else {}
    tts_kwargs = {"language": settings.tts_language}
    if settings.tts_voice:
        tts_kwargs["voice"] = settings.tts_voice
    return AgentSession(
        stt=inference.STT(
            settings.stt_model,
            language=settings.stt_language,
            extra_kwargs=stt_extra,
            # A second provider if the first fails; LiveKit retries each before switching.
            fallback=settings.stt_fallback_model or NOT_GIVEN,
        ),
        tts=inference.TTS(settings.tts_model, **tts_kwargs),
        turn_handling=TurnHandlingOptions(
            turn_detection=inference.TurnDetector(),
            # Candidates pause to think: wait for quiet, longer when the sentence sounds unfinished.
            endpointing={
                "min_delay": settings.endpoint_min_delay,
                "max_delay": settings.endpoint_max_delay,
            },
            # The candidate can talk over Aria: she stops and listens.
            interruption={"enabled": True, "min_duration": 0.5},
        ),
        user_away_timeout=None,  # silence is handled by AriaAgent.silence_steps
    )


server = AgentServer()


@server.rtc_session(agent_name=settings.agent_name)
async def entrypoint(ctx: JobContext) -> None:
    meta = json.loads(ctx.job.metadata or "{}")
    application_id = meta.get("application_id")
    if not application_id:
        log.error("dispatch without an application_id; leaving the room")
        ctx.shutdown(reason="no application")
        return
    interview = InterviewSession.for_application(
        get_store(), application_id, get_llm(live=True), settings.llm_interview_model,
        "browser", room=ctx.room.name,
    )  # fmt: skip
    session = build_session(interview)
    agent = AriaAgent(interview, ctx, LatencyLog(f"{application_id}-{int(time.time())}"))
    agent.candidate_identity = f"candidate-{application_id}"
    session.on("user_state_changed", agent.on_user_state)
    session.on("agent_state_changed", agent.on_agent_state)
    session.on("user_input_transcribed", agent.on_transcribed)
    session.on("error", agent.on_session_error)
    ctx.room.on("participant_disconnected", agent.on_participant_disconnected)
    ctx.room.on("participant_connected", agent.on_participant_connected)
    ctx.room.on("track_subscribed", agent.on_track_subscribed)
    ctx.add_shutdown_callback(agent.on_shutdown)
    # record=False: LiveKit Cloud's own session recording (audio, transcripts) stays off.
    # Audio is kept only after the candidate's spoken yes, and only on our side.
    # close_on_disconnect=False: a refresh or dropped line gets REJOIN_WINDOW_S to come back.
    await ctx.connect()  # the room must be joined before the session links to the candidate
    await session.start(
        room=ctx.room,
        agent=agent,
        record=False,
        room_options=room_io.RoomOptions(
            participant_identity=agent.candidate_identity, close_on_disconnect=False
        ),
    )


if __name__ == "__main__":
    agents.cli.run_app(server)
