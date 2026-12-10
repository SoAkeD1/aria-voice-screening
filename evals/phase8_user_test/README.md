# Real-user test: 5 friends, one call each

Goal: see how Aria works with real people, not test bots. About 15 minutes per person.

## Before you start

- Use the deployed site (or your laptop with `npm run dev` and the voice agent running).
- Each friend needs a resume: their own, or one of the sample resumes in `evals/resumes/synthetic/`
  if they'd rather not share theirs. A sample resume is fine; they answer as themselves anyway.
- Quiet room, headphones or earphones, Chrome or Edge.

## Consent (read this to each person, and get a clear yes)

> "This is a test of an AI interviewer I'm building. You'll talk to it for about 8 minutes.
> Your voice is recorded and turned into text, and the AI rates your answers. Only I will see
> it, it's only used to improve the project, and I'll delete everything right after we finish.
> You can stop at any time. Is that okay?"

If they say no, thank them and don't run the test.

## The test

1. They open `/apply`, fill the form with their real first name and a made-up email
   (for example `friend1@example.com`), attach the resume and tick consent.
2. They wait for the "Aria is ready to call you" card and answer.
3. They take the whole call as if it were a real first-round screening. Ask them to try at
   least once to interrupt Aria, and once to pause mid-answer to think.
4. You don't help during the call. Note anything that goes wrong (on paper, not in the app).

## The 5 questions (right after the call)

Questions 1 to 4: 1 = strongly disagree, 5 = strongly agree.

1. **q1_natural**: The conversation felt natural; Aria let me finish and responded to what I said.
2. **q2_fair**: The questions were fair and relevant to my experience.
3. **q3_understood**: Aria understood what I said (my accent and the way I talk).
4. **q4_comfortable**: I'd be comfortable doing a real first-round screening this way.
5. **q5_change**: What one thing would you change? (free text)

Write each person's answers as one row in `feedback.csv` (in this folder). Use a nickname, not
their full name, in the `tester` column.

## Afterwards: delete their data

1. In `/hr`, open their candidate page, scroll to **Delete this candidate**, give the reason
   "user test, deleted after session", and confirm. This removes the resume, the recording, the
   transcript and the scores.
2. Put `yes` in the `data_deleted` column of their row.
3. Before deleting, you may write down (without names) the score and anything odd you noticed,
   for the report.

Then run `uv run python -m evals.phase8 report`: the "Real users" section reads `feedback.csv`.
