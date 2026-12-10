# Phase 5: how to test the call flow yourself

Start the app and Aria's voice worker exactly as in `docs/phase4_how_to_test.md`, steps 1–2
(terminal 1: `npm run dev`; terminal 2: the WSL worker).

## 1. The incoming call

1. Apply at http://localhost:3000/apply with a sample resume.
2. Stay on the status page. Within about a minute an **Aria is ready to call you** card appears.
3. Click **Not now**: the card is replaced by a note with your private call link. Click
   **take the call** in that note.
4. The address now ends in `?k=...`. That part is your private key. Delete it from the address
   bar and press Enter, then click **Join the call**: you should see "This call link is not valid."
   Go back to the page with the key.

## 2. Recording only after you agree

1. Join the call. Aria asks whether now is a good time (say yes), then asks to record (say yes).
2. After the call, the file `data/recordings/<call id>.wav` exists. Open it: your voice is on
   the left, Aria's on the right, and it **starts after** your "yes" to recording. Nothing
   before that is in it.
3. Try again and say **no** to recording: Aria ends politely, and no recording file is made.

## 3. Dropping and rejoining

1. During the interview, after a few questions, close the browser tab (or turn Wi-Fi off).
2. Within 10 minutes, open your status page again and click **Answer** (or reopen the call
   link). Aria says "Welcome back. Let's carry on." and repeats the question she was on.
3. Drop again and do **not** come back. After 10 minutes your status page says the call was
   cut short, and the call can be taken again from the same link.

## 4. Time limit

A call never runs past 12 minutes: Aria closes politely 20 seconds before. (Hard to test by
hand; it is checked in code by `core/tests/test_interview_session.py::test_time_limit_closes_politely_as_incomplete`.)

## 5. If Aria's worker crashes

Stop terminal 2 (Ctrl+C) in the middle of a call. Within about a minute and a half, the status
page shows the call as cut short, never stuck "in call".
Start terminal 2 again, and the candidate can take the call again from their link.
