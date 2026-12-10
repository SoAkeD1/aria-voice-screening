"""The call recording: a stereo WAV with the candidate on the left and Aria on the right.

Started only after the candidate's spoken yes to recording; nothing is buffered before that.
Audio is placed by time, so a transcript turn's offset maps to the same moment in the file.
No LiveKit here: the voice worker feeds 16 kHz mono 16-bit PCM bytes in.
"""

import wave
from pathlib import Path

import numpy as np

RATE = 16000
MAX_SECONDS = 13 * 60  # a little over the 12-minute call limit


class StereoRecorder:
    def __init__(self) -> None:
        self.left = np.zeros(0, dtype=np.int16)  # candidate
        self.right = np.zeros(0, dtype=np.int16)  # Aria
        self.right_cursor = 0  # where Aria's next sample goes (her audio arrives in bursts)

    @staticmethod
    def _place(track: np.ndarray, start: int, pcm: np.ndarray) -> np.ndarray:
        start = max(0, start)
        end = min(start + len(pcm), MAX_SECONDS * RATE)
        if end <= start:
            return track
        if len(track) < end:
            track = np.concatenate([track, np.zeros(end - len(track), dtype=np.int16)])
        track[start:end] = pcm[: end - start]
        return track

    def add_candidate(self, pcm: bytes, at_s: float) -> None:
        """Candidate audio heard `at_s` seconds after recording started."""
        self.left = self._place(self.left, int(at_s * RATE), np.frombuffer(pcm, dtype=np.int16))

    def add_aria(self, pcm: bytes, at_s: float) -> None:
        """Aria's audio arrives faster than real time, so each chunk follows the previous one,
        and a new utterance starts no earlier than the moment it is produced."""
        samples = np.frombuffer(pcm, dtype=np.int16)
        start = max(self.right_cursor, int(at_s * RATE))
        self.right = self._place(self.right, start, samples)
        self.right_cursor = start + len(samples)

    def new_aria_utterance(self, at_s: float) -> None:
        self.right_cursor = max(self.right_cursor, int(at_s * RATE))

    def save(self, path: Path) -> float:
        """Write the WAV. Returns its length in seconds."""
        n = max(len(self.left), len(self.right))
        stereo = np.zeros((n, 2), dtype=np.int16)
        stereo[: len(self.left), 0] = self.left
        stereo[: len(self.right), 1] = self.right
        path.parent.mkdir(parents=True, exist_ok=True)
        with wave.open(str(path), "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(RATE)
            w.writeframes(stereo.tobytes())
        return n / RATE
