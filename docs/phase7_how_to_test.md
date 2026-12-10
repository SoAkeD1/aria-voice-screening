# Phase 7: how to test the HR dashboard yourself

## 0. One-time setup: your HR login

1. Make a password hash (it asks for the password twice; nothing is shown or saved):

   ```powershell
   uv run python -m core.hr_auth
   ```

2. Open `.env` and fill in:
   - `HR_USERS=you@yourmail.com=<the hash it printed>` (more people: separate with commas)
   - `SESSION_SECRET=` any random text of 32+ characters. To make one:
     `uv run python -c "import secrets; print(secrets.token_urlsafe(32))"`
   - Optional: `WEBHOOK_URL=` a URL that should receive newly scored candidates (for a quick
     test, a free https://webhook.site address shows what arrives).
3. Restart `npm run dev`.

## 1. Login and privacy

1. Open http://localhost:3000/hr. You are sent to the login page.
2. Log in with a wrong password: "Email or password is wrong."
3. Log in properly: the list of screened candidates opens.
4. In a private window (logged out), open http://localhost:8000/hr/candidates directly:
   it answers `{"detail":{"message":"Please log in."}}`. The same for any `/hr/...` address,
   including recordings and the CSV.

## 2. The ranked list

- Candidates who need a person's check sit in their own yellow box at the top.
- The rest are ranked by score. Logistics problems show as yellow flags (Notice, CTC, ...) and do
  not move anyone up or down.
- Try the filters (status, notice period, flags) and **Clear filters**.
- On a phone (or a narrow window) the table becomes one card per candidate.
- Finish a new screening call: within about a minute of scoring it appears in the list without
  a refresh.

## 3. One candidate

1. Click a name. You see the score, coverage, the summary, logistics, each competency with its
   rating, quotes and reasoning, and the full transcript with the recording.
2. **Quote-to-audio:** click a quote (it says "▶ play"). The transcript scrolls to that turn,
   highlights it, and the recording plays from that moment.
3. **Change a rating:** click "Change rating", pick a new value. Saving with no reason is
   refused. With a reason, the final score updates and the activity log at the bottom records it
   with your email.
4. **Decisions:** Shortlist, Do not select (reason required), Request another call (reason
   required), Mark as checked (for needs-review candidates). Each is in the activity log.

## 4. CSV and webhook

- **Export CSV** downloads `aria-shortlist.csv`: rank, name, role, status, score, coverage,
  flags, notice days, top strength, top concern. Open it in Excel or Google Sheets.
- With `WEBHOOK_URL` set, each newly scored candidate is POSTed there as JSON
  (`{"event": "candidate_scored", "candidate": {...}}`). A failed delivery is retried and never
  changes the candidate's status.
