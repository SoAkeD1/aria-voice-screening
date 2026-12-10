# Phase 4: how to test Aria's voice (about 20 minutes)

You need: Chrome or Edge, a microphone (your fifine mic works), this PC on, and the LiveKit keys
already in `.env`. Voice minutes use the free LiveKit credit (about $0.03 per call minute).

## 1. Start everything (two terminals)

Terminal 1, PowerShell, in `C:\Users\shrim\GDG` (API, job worker and web app):

```powershell
npm run dev
```

Terminal 2, PowerShell (Aria's voice worker, inside WSL):

```powershell
wsl -d Ubuntu -- bash -lc 'cd /mnt/c/Users/shrim/GDG && $HOME/aria-venv/bin/python -m agent.voice_agent start'
```

Wait until terminal 2 prints `registered worker`.

## 2. Get an application ready for a call

1. Open http://localhost:3000/apply in Chrome.
2. Fill in the form with your own details (any real-looking email), attach one of the sample
   resumes from `evals/resumes/`, tick the consent box, and submit.
3. The status page says the interview is being prepared. After up to a minute an
   **Aria is ready to call you** card appears. Click **Answer**.

(Or reuse the test application: open http://localhost:3000/applications/885f628bda234c0e8131543fef68f942
and click **Answer**. The call page needs the private `?k=...` part of the link, so always go
through the status page. If no card appears, tell Claude to reset the application.)

## 3. The three spoken checks

On the call page: click **Test microphone** and speak (the green bar should move), then click
**Join the call**. Allow the microphone when Chrome asks. If you hear nothing, click
**Click to hear Aria**.

1. **Pause check.** When Aria asks about your project, start answering, stop for a slow count
   of three in the middle of a sentence ("The hardest part was... [one, two, three] ...the
   retrieval quality"), then finish. Aria must not start talking during your pause.
2. **Interrupt check.** While Aria is asking any question, start talking over her ("Sorry,
   can you repeat that?"). She must stop speaking within about a second and listen.
3. **Full interview.** Answer normally until Aria says goodbye (about 7 to 8 minutes). The page
   then says the call has ended.

Note anything odd (cut off, slow replies, wrong words in the captions) and tell Claude.

## 4. Record the 15 STT test clips (about 5 minutes)

In PowerShell, in `C:\Users\shrim\GDG`:

```powershell
uv run python -m evals.record_clips
```

For each sentence: press Enter, read it aloud normally, press Enter. The clips stay on this PC.

For the Sarvam side of the comparison, sign up at https://dashboard.sarvam.ai (Rs 100 free
credit), create an API key, and put it in `.env` as `SARVAM_API_KEY=`. Then tell Claude
"clips recorded" and it runs the comparison and the latency report.
