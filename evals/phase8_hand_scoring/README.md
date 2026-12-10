# Hand-scoring the 24 test transcripts

Your scores are the reference that Aria's scores are measured against, so they must be made
**before you see any AI score**. About 2 hours for one person; a second person makes the result
much stronger.

1. Open `transcripts.md` (24 transcripts, named T01 to T24 in random order) and
   `docs/rubric_ai_engineer.md` (what each level 1 to 5 means for each competency).
2. Copy `scores_template.csv` to `scores.csv` (same folder) and open it in Excel or Google Sheets.
3. For each transcript, give each competency C01 to C09 a rating from **1 to 5**, or **NE**
   (not evaluated) when the candidate said nothing you could rate it on.
   - Rate only what the candidate said. Logistics (city, salary, notice) are not scored.
   - Don't guess: if there's no evidence, use NE.
4. Put your name in the `scorer` column. A second person adds their own rows (same codes,
   their name); don't look at each other's scores until both are done.
5. Save `scores.csv` as CSV (UTF-8).

Then tell Claude "hand scores are in". Until the final stage is run, don't open
`evals/results/phase8/` or the report, so the AI scores can't influence yours.

Regenerate this sheet (it never changes): `uv run python -m evals.phase8 sheet`.
