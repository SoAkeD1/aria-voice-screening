# 3-minute demo script

Likely questions and short answers: [demo_qa.md](demo_qa.md).

**Before you start:** `DEMO_MODE=true` (four labelled sample candidates are in the list), the
voice agent running, one browser window logged in to `/hr`, a second window on `/apply`,
microphone tested, and the backup recording (below) open in another tab.

| Time | Show | Say |
|---|---|---|
| 0:00–0:20 | The HR list | "Screening the first round takes a recruiter hours of calls. Aria does it automatically, and a person still makes every decision." |
| 0:20–0:45 | `/apply`: fill the form, attach a resume, tick consent | "A candidate applies. Aria reads the resume as untrusted data and plans questions about their own projects." |
| 0:45–1:00 | The status page; the "Aria is ready to call you" card | "Within about a minute the interview is ready. The link is private and expires in 7 days." |
| 1:00–1:50 | The call: answer the first two questions, interrupt Aria once | "She says she's an AI, asks before recording, and stops when you talk over her. She waits if you pause mid-sentence." Hang up after two answers to save time. |
| 1:50–2:30 | Back to `/hr`; open a demo candidate (Meera) | "Each rating quotes the candidate's own words. Click a quote and you hear that moment." (Use a real candidate with a recording to play audio; demo candidates have none.) |
| 2:30–2:45 | The needs-review section; logistics flags | "Too little evidence goes to a person, not to a low score. Notice period and salary are flags; they never change the score." |
| 2:45–3:00 | "Delete this candidate"; the privacy page | "Candidates can ask for deletion; one click removes the resume, audio, transcript and scores. Data also expires automatically." |

## If something fails live

- **Voice call doesn't connect:** switch to the backup recording at the 1:00 mark and keep
  talking over it.
- **Scoring is slow (Gemini busy):** say so, and show the demo candidates, which are already
  scored.
- **Wi-Fi drops:** the backup recording covers the whole demo.

## Backup recording plan

1. The day before, record the full 3 minutes with the Windows Snipping Tool (screen recording)
   or OBS, with your microphone on.
2. Do one real call, start to finish, so a real candidate with audio is in the list.
3. Keep the file on the laptop (not only online) and open it in a second tab before you start.
