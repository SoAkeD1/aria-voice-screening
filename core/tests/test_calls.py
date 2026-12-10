"""Phase 5: private call links, the stereo recording and the one-active-call rule."""

import wave
from datetime import datetime, timedelta

import numpy as np

from core import call_links
from core.calls import active_call
from core.models import Call, now
from core.recording import RATE, StereoRecorder
from core.store import JsonStore

SECRET = "x" * 40
APPLIED = datetime(2026, 12, 1, 10, 0)


def test_call_link_round_trip_and_tampering():
    key = call_links.link_key(SECRET, "app1", APPLIED)
    t = APPLIED.timestamp() + 3600
    assert call_links.check_key(SECRET, "app1", key, now=t) == "ok"
    assert call_links.check_key(SECRET, "app2", key, now=t) == "invalid"  # other application
    assert call_links.check_key("y" * 40, "app1", key, now=t) == "invalid"  # other server
    expires, sig = key.split(".")
    longer = f"{int(expires) + 86400}.{sig}"  # trying to extend the link
    assert call_links.check_key(SECRET, "app1", longer, now=t) == "invalid"
    assert call_links.check_key(SECRET, "app1", "garbage", now=t) == "invalid"
    late = APPLIED.timestamp() + (call_links.LINK_DAYS + 1) * 86400
    assert call_links.check_key(SECRET, "app1", key, now=late) == "expired"


def test_recording_places_both_voices_on_their_own_channel(tmp_path):
    rec = StereoRecorder()
    tone = (np.ones(RATE // 2, dtype=np.int16) * 1000).tobytes()  # 0.5 s
    rec.add_candidate(tone, at_s=1.0)
    rec.new_aria_utterance(at_s=2.0)
    rec.add_aria(tone, at_s=2.0)
    rec.add_aria(tone, at_s=2.0)  # arrives in a burst: follows the first chunk
    seconds = rec.save(tmp_path / "r.wav")
    assert seconds == 3.0
    with wave.open(str(tmp_path / "r.wav")) as w:
        assert w.getnchannels() == 2 and w.getframerate() == RATE
        data = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).reshape(-1, 2)
    left, right = data[:, 0], data[:, 1]
    assert left[:RATE].max() == 0 and left[RATE : RATE + RATE // 2].min() == 1000
    assert right[: 2 * RATE].max() == 0 and right[2 * RATE :].min() == 1000
    assert left[2 * RATE :].max() == 0  # nothing of Aria leaks into the candidate channel


def test_only_a_live_call_counts_as_active(tmp_path):
    store = JsonStore(tmp_path)
    assert active_call(store, "a1") is None
    stale = now() - timedelta(minutes=5)
    store.insert(Call(application_id="a1", started_at=stale, heartbeat_at=stale, room="old"))
    assert active_call(store, "a1") is None  # worker stopped beating: not active
    store.insert(Call(application_id="a1", started_at=now(), heartbeat_at=now(), room="new"))
    assert active_call(store, "a1").room == "new"
    store.insert(Call(application_id="a1", channel="text", started_at=now()))
    assert active_call(store, "a1").room == "new"  # text chats never block a voice call
