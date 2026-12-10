# Finishing the Gemini work: steps

The free Gemini quota resets every day at **1:30 pm India time** (midnight US Pacific time).
Scoring uses `gemini-3.6-flash`, which allows **about 20 requests a day** per Google project.
Run every command in PowerShell, in `C:\Users\shrim\GDG`.

## Step 0 (optional, do it once): double the daily quota

Your current backup key (`GEMINI_API_KEY_BACKUP`) is in the **same** Google project as the main
key, so it adds nothing. A key from a **new** project adds 20 more requests a day, and Aria
switches to it automatically when the first key runs out.

1. Follow `docs/second_gemini_key.txt` to create a key in a **new** project.
2. In `.env`, replace the value after `GEMINI_API_KEY_BACKUP=` with the new key.
3. Check it:

```powershell
npm run check
```

That cuts Phase 8 from about 8 days to about 4.

## Step 1: Phase 6 sample check (day 1, after 1:30 pm, 8 requests, about 5 minutes)

```powershell
uv run python -m evals.score_samples
```

It writes `docs/phase6_scoring.md`. Tell Claude "sample check done" (or paste the error).

## Step 2: live voice check (day 1, about 10 minutes, about $0.15 of LiveKit credit)

This checks that Aria waits while you pause in the middle of an answer. The call is scored
afterwards, which uses about 4 Gemini requests, so do it after Step 1.

1. Terminal 1:

```powershell
npm run dev
```

2. Terminal 2. Wait until it prints `registered worker`:

```powershell
wsl -d Ubuntu -- bash -lc 'cd /mnt/c/Users/shrim/GDG && $HOME/aria-venv/bin/python -m agent.voice_agent start'
```

3. Open http://localhost:3000/apply, apply with a sample resume from `evals/resumes/`, and
   click **Answer** when the call card appears.
4. When Aria asks about your project, start answering, stop in the middle of a sentence for a
   slow count of three, then finish. **Aria must not talk during your pause.**
5. Finish the interview. A few minutes later the candidate shows up in `/hr` with a score.
6. Tell Claude whether Aria waited, and whether a score appeared.

## Step 3: Phase 8 scoring (after you finish hand-scoring, then once a day)

**Do your hand-scoring first** (`evals/phase8_hand_scoring/README.md`). The AI scores must not
exist before your own scores do.

Each day after 1:30 pm, run the next command that still has work left. Each one stops by itself
when the day's quota is used up. Run it again the next day, and it carries on where it stopped.

1. Tuning set (12 transcripts, about 36 requests, 1 to 2 days):

```powershell
uv run python -m evals.phase8 run --stage tune
```

   When it says `0 left`, tell Claude "tuning scored". Claude compares it with your scores and
   may improve the scoring prompt. If the prompt changes, the tuning set is scored again.
2. Final set (untouched 12, consistency, fairness, manipulation: about 117 requests, 3 to 6
   days):

```powershell
uv run python -m evals.phase8 run --stage final
```

3. When it says `0 left`, write the report:

```powershell
uv run python -m evals.phase8 report
```

   Tell Claude "final scored": Claude explains the worst 3 failures in
   `docs/evaluation_report.md`.

See progress any time (no requests used):

```powershell
uv run python -m evals.phase8 status
```

## Total

| Step | Requests | Days with 1 project | Days with 2 projects |
|---|---|---|---|
| 1. Sample check | 8 | day 1 | day 1 |
| 2. Live voice check | about 4 | day 1 | day 1 |
| 3. Phase 8 tuning | about 36 (more if the prompt changes) | 2 | 1 |
| 3. Phase 8 final | about 117 | 6 | 3 |

Don't run scoring from two places at once (for example the deployed server and your laptop
with the same keys): they share the same daily quota.
