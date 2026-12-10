"""A scripted test candidate that joins a real voice call, for checks before a human tries it.

    # in WSL, with the voice worker running:
    UV_PROJECT_ENVIRONMENT=$HOME/aria-venv uv run python -m evals.voice_bot <application_id>

It joins the room like the browser does (same dispatch), listens to Aria's captions, and answers
with text-to-speech. Two checks are built in:
  - pause: the first project answer is spoken in two halves with a 3-second gap; Aria must not
    start speaking in the gap.
  - interrupt: once, the bot starts talking 1.5 s into one of Aria's questions; Aria must stop.
The agent writes its own per-turn latency log (data/latency/). Cost: one full interview, about
$0.25 of LiveKit Inference credit. This is a test tool; real candidates use the browser.
"""

import asyncio
import json
import os
import time
from datetime import timedelta
from secrets import token_hex

from livekit import api, rtc
from livekit.agents import inference

from core.calls import REJOIN_WINDOW_S
from core.config import get_settings

RATE = 24000
PROJECT_ANSWERS = [
    "The hardest part was retrieval quality. Our answers missed the right policy section, so I "
    "changed the chunking to follow headings and added BM25 next to the embeddings.",
    "I chose hybrid retrieval because the documents had many exact policy codes, and dense "
    "embeddings alone kept missing them. It was simpler than fine-tuning a model.",
    "We built a golden set of two hundred real questions and checked the top three results. "
    "Recall went from about sixty percent to eighty five percent.",
    "I would first reproduce the problem with a small test, then look at the logs and the "
    "retrieved chunks before changing the prompt.",
    "I enjoy turning messy business workflows into tools people actually use every day.",
    "I explain it with a simple example from their own work, and I check that they can say it "
    "back in their own words.",
]
# A pause in the middle of a sentence, as a person thinking would make.
PAUSE_FIRST = "The hardest part was retrieval quality, because our answers kept missing"
PAUSE_SECOND = (
    "the right policy section. So I changed the chunking to follow headings, and added BM25 "
    "next to the embeddings."
)


# --pause-early: the same mid-sentence pause, in the experience answer (about 3 turns in), so the
# check costs a one-minute call instead of reaching the project question after the logistics.
EARLY_FIRST = "I have about two years of experience, mostly"
EARLY_SECOND = "building retrieval systems for customer support."


def answer_for(question: str, state: dict) -> str:
    q = question.lower()
    rules = [
        (("good time", "short interview"), "Yes, now is a good time."),
        (("recorded", "transcribed", "okay with you"), "Yes, that's fine."),
        (("just to confirm", "is that right", "correct?"), "Yes, that's right."),
        (("based in", "located", "which city", "relocat", "hybrid", "office"),
         "Yes, I'm based in Pune and three days in the office works for me."),
        (("notice",), "My notice period is thirty days."),
        (("ctc", "salary", "compensation", "expecting"), "I'm expecting about eighteen lakh per year."),
        (("join",), "I can join within thirty days."),
        (("how many years", "experience do you have", "months"), "About two years of experience."),
        (("questions for", "anything you'd like to ask", "any questions"), "No, thank you. That's all."),
        (("still there",), "Yes, sorry, I'm here."),
    ]  # fmt: skip
    for keys, reply in rules:
        if any(k in q for k in keys):
            return reply
    reply = PROJECT_ANSWERS[state["project"] % len(PROJECT_ANSWERS)]
    state["project"] += 1
    return reply


class Bot:
    def __init__(self, tts: inference.TTS):
        self.tts = tts
        self.room = rtc.Room()
        self.source = rtc.AudioSource(RATE, 1)
        self.agent_state = "initializing"
        self.state_changed = asyncio.Event()
        self.last_aria_text = ""
        self.aria_texts: list[str] = []
        self.log: list[dict] = []
        self.done = asyncio.Event()

    async def connect(self, url: str, token: str) -> None:
        self.room.on("participant_attributes_changed", self._on_attrs)
        self.room.on("disconnected", lambda *_: self.done.set())
        self.room.register_text_stream_handler("lk.transcription", self._on_text)
        await self.room.connect(url, token)
        track = rtc.LocalAudioTrack.create_audio_track("mic", self.source)
        opts = rtc.TrackPublishOptions(source=rtc.TrackSource.SOURCE_MICROPHONE)
        await self.room.local_participant.publish_track(track, opts)

    def _on_attrs(self, changed: dict, participant) -> None:
        if "lk.agent.state" in changed:
            self.agent_state = changed["lk.agent.state"]
            self.state_changed.set()
            self.log.append({"t": time.time(), "agent_state": self.agent_state})

    def _on_text(self, reader, identity: str) -> None:
        if identity == self.room.local_participant.identity:
            return

        async def read() -> None:
            text = await reader.read_all()
            if text.strip():
                self.last_aria_text = text
                self.aria_texts.append(text)

        asyncio.create_task(read())

    async def wait_state(self, want: str, timeout: float) -> bool:
        end = time.monotonic() + timeout
        while self.agent_state != want:
            self.state_changed.clear()
            left = end - time.monotonic()
            if left <= 0:
                return False
            try:
                await asyncio.wait_for(self.state_changed.wait(), left)
            except TimeoutError:
                return False
        return True

    async def say(self, text: str) -> None:
        async for chunk in self.tts.synthesize(text):
            await self.source.capture_frame(chunk.frame)
        await self.source.wait_for_playout()

    async def silence(self, seconds: float) -> None:
        frame = rtc.AudioFrame(b"\0\0" * (RATE // 50), RATE, 1, RATE // 50)
        for _ in range(int(seconds * 50)):
            await self.source.capture_frame(frame)
        await self.source.wait_for_playout()


async def run(
    application_id: str,
    drop: bool = False,
    leave_at: int | None = None,
    pause_early: bool = False,
    drop_s: float = 8,
) -> None:
    import aiohttp

    s = get_settings()
    for name, value in (("LIVEKIT_URL", s.livekit_url), ("LIVEKIT_API_KEY", s.livekit_api_key),
                        ("LIVEKIT_API_SECRET", s.livekit_api_secret)):  # fmt: skip
        if value:
            os.environ.setdefault(name, value)
    room = f"call-{application_id}-bot{token_hex(2)}"
    dispatch = api.RoomAgentDispatch(
        agent_name=s.agent_name, metadata=json.dumps({"application_id": application_id})
    )
    token = (
        api.AccessToken(s.livekit_api_key, s.livekit_api_secret)
        .with_identity(f"candidate-{application_id}")
        .with_ttl(timedelta(minutes=20))
        .with_grants(api.VideoGrants(room_join=True, room=room))
        .with_room_config(  # same room settings as a real candidate's (api/channels.py)
            api.RoomConfiguration(agents=[dispatch], departure_timeout=REJOIN_WINDOW_S + 60)
        )
        .to_jwt()
    )
    results: dict = {"room": room, "pause_cut_off": None, "interrupt_stop_s": None, "turns": 0}
    if drop:
        results |= {"question_before_drop": None, "after_rejoin": None, "rejoin_s": None}
    async with aiohttp.ClientSession() as http:
        bot = Bot(inference.TTS(s.tts_model, voice="", language=s.tts_language, http_session=http))
        await bot.connect(s.livekit_url, token)
        state = {"project": 0, "paused": False, "interrupted": False}
        started = time.monotonic()
        while not bot.done.is_set() and time.monotonic() - started < 15 * 60:
            if not await bot.wait_state("speaking", 60):
                break
            if drop and results["turns"] == 3 and results["after_rejoin"] is None:
                # Drop check: leave while Aria waits for an answer, come back drop_s later.
                await bot.wait_state("listening", 60)
                await asyncio.sleep(0.6)
                results["question_before_drop"] = bot.last_aria_text
                await bot.room.disconnect()
                await asyncio.sleep(drop_s)
                bot = Bot(bot.tts)
                t0 = time.monotonic()
                await bot.connect(s.livekit_url, token)
                await bot.wait_state("speaking", 30)
                await bot.wait_state("listening", 60)
                await asyncio.sleep(0.6)
                results["rejoin_s"] = round(time.monotonic() - t0, 1)
                results["after_rejoin"] = bot.last_aria_text
                await bot.say(answer_for(bot.last_aria_text, state))
                results["turns"] += 1
                continue
            if leave_at is not None and results["turns"] >= leave_at:
                results["left_for_good"] = True
                break  # the worker should close the call as incomplete after its rejoin wait
            # Interrupt check: once, after a few turns, talk over Aria's question.
            if results["turns"] == 6 and not state["interrupted"]:
                state["interrupted"] = True
                await asyncio.sleep(1.5)
                t0 = time.monotonic()
                talk = asyncio.create_task(bot.say("Sorry, could you say that again?"))
                stopped = await bot.wait_state("listening", 6) or bot.agent_state == "thinking"
                results["interrupt_stop_s"] = round(time.monotonic() - t0, 2) if stopped else None
                await talk
                results["turns"] += 1
                continue
            if not await bot.wait_state("listening", 60):
                break
            await asyncio.sleep(0.6)  # captions settle; a human also takes a moment
            question = bot.last_aria_text
            if bot.done.is_set():
                break
            reply = answer_for(question, state)
            early = pause_early and reply == "About two years of experience."
            if (early or (reply == PROJECT_ANSWERS[0] and not pause_early)) and not state["paused"]:
                state["paused"] = True
                await bot.say(EARLY_FIRST if early else PAUSE_FIRST)
                gap_start = time.time()
                await bot.silence(3.0)
                spoke = any(
                    e.get("agent_state") in ("thinking", "speaking") and e["t"] >= gap_start
                    for e in bot.log
                )
                results["pause_cut_off"] = spoke
                await bot.say(EARLY_SECOND if early else PAUSE_SECOND)
            else:
                await bot.say(reply)
            results["turns"] += 1
        results["aria_lines"] = len(bot.aria_texts)
        results["last_aria_line"] = bot.aria_texts[-1] if bot.aria_texts else ""
        await bot.room.disconnect()
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="Scripted test candidate for a voice interview.")
    ap.add_argument("application_id")
    ap.add_argument("--drop", action="store_true", help="hang up after 3 turns, then rejoin")
    ap.add_argument("--drop-seconds", type=float, default=8, help="how long to stay away")
    ap.add_argument("--leave-at", type=int, help="leave for good after this many turns")
    ap.add_argument("--pause-early", action="store_true", help="pause in the experience answer")
    a = ap.parse_args()
    asyncio.run(run(a.application_id, a.drop, a.leave_at, a.pause_early, drop_s=a.drop_seconds))
