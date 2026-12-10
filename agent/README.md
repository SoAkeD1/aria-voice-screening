# agent/

- `voice_agent.py`: Aria's LiveKit voice worker (Phase 4). It joins a call room, turns speech
  into text, passes each turn to `core.interview.InterviewSession` (the same brain as the text
  chat), and speaks the reply. It holds no interview logic of its own.
- `text_chat.py`: the same interview in the terminal, no voice.

## Running the voice worker on this PC

Windows Smart App Control blocks one unsigned LiveKit library (`livekit-local-inference`), so
the worker runs in WSL Ubuntu. The API and web app still run on Windows.

One-time setup (already done on this PC):

```bash
# in WSL Ubuntu
python3 -m venv ~/.uvtool && ~/.uvtool/bin/pip install uv==0.13.0
cd /mnt/c/Users/shrim/GDG && UV_PROJECT_ENVIRONMENT=$HOME/aria-venv ~/.uvtool/bin/uv sync --frozen
```

Start it (leave it running):

```bash
wsl -d Ubuntu -- bash -lc 'cd /mnt/c/Users/shrim/GDG && $HOME/aria-venv/bin/python -m agent.voice_agent start'
```

It reads the same `.env` as everything else. Per-turn latency goes to `data/latency/`.

## Call safety (Phase 5)

- **Recording** starts only after the candidate's spoken yes. The file is
  `data/recordings/<call id>.wav`: candidate on the left channel, Aria on the right. The call
  record stores `recording_offset_ms`, so a transcript turn's time maps to the audio.
  LiveKit Cloud's own recording stays off (`record=False`).
- **Rejoin**: if the candidate drops, Aria waits 10 minutes in the same room. Reopening the
  call link puts them back in that room; Aria says "Welcome back" and repeats her question.
  After 10 minutes the call ends as incomplete, and the link works again for a fresh call.
- **One active call per application**: the API sends a second join to the live room instead
  of starting a new one.
- **Time limit**: 12 minutes; Aria closes politely 20 seconds before.
- **Heartbeat**: the worker updates the call every 10 seconds. If it stops (crash, power
  cut), the job worker (`api/worker.py`) marks the call abandoned and the application
  incomplete within about 75 seconds.
- **Provider failure**: speech-to-text falls back to `STT_FALLBACK_MODEL`. If a provider fails
  for good, Aria apologises, the call is saved, and the application is marked incomplete.
