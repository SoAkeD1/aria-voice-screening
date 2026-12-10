"""Record the 15 STT test clips from your microphone (Windows is fine).

    uv run python -m evals.record_clips          # all 15
    uv run python -m evals.record_clips 03 07    # only some

For each sentence: press Enter, read it aloud at a normal pace, press Enter again.
Clips are saved as 16 kHz mono WAV in evals/stt_clips/. They are your voice: they stay on this
PC (the folder is git-ignored) and are sent only to the two STT providers being compared.
"""

import json
import sys
import threading
import wave
from pathlib import Path

import numpy as np
import sounddevice as sd

DIR = Path(__file__).resolve().parent / "stt_clips"
RATE = 16000


def record_one(path: Path) -> float:
    chunks: list[np.ndarray] = []
    stop = threading.Event()

    def cb(indata, frames, t, status):
        chunks.append(indata.copy())

    input("  Press Enter, then read the sentence...")
    with sd.InputStream(samplerate=RATE, channels=1, dtype="int16", callback=cb):
        threading.Thread(
            target=lambda: (input("  Recording. Press Enter when done."), stop.set())
        ).start()
        stop.wait()
    audio = np.concatenate(chunks) if chunks else np.zeros((0, 1), dtype=np.int16)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(audio.tobytes())
    return len(audio) / RATE


def main() -> None:
    refs = json.loads((DIR / "references.json").read_text(encoding="utf-8"))
    wanted = set(sys.argv[1:])
    print(f"Microphone: {sd.query_devices(kind='input')['name']}\n")
    for ref in refs:
        if wanted and ref["id"] not in wanted:
            continue
        print(f"Clip {ref['id']}:  {ref['text']}")
        secs = record_one(DIR / f"clip_{ref['id']}.wav")
        print(f"  saved ({secs:.1f} s)\n")
    print("Done. Next: tell Claude the clips are recorded.")


if __name__ == "__main__":
    main()
