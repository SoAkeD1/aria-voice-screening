# evals/

Test sets used to measure Aria: sample resumes (Phase 2), simulated candidate personas (Phase 3),
STT clips (Phase 4) and hand-scored transcripts (Phase 8).

## Phase 8: evaluation

- `phase8_cases.py`: the 24 hand-written test transcripts (8 strong, 8 average, 8 weak).
- `phase8_hand_scoring/`: the blind sheet for human scores (start with its README).
- `phase8_user_test/`: guide, consent text and feedback sheet for the 5-person test.
- `uv run python -m evals.phase8 status`: what is scored and how many Gemini requests are left.
- `uv run python -m evals.phase8 run --stage tune` (12 tuning transcripts, about 36 requests),
  then `--stage final` (untouched 12, consistency, fairness, manipulation: about 117 requests).
  Each run stops cleanly at the free daily quota; run it again the next day to carry on.
- `uv run python -m evals.phase8 report`: writes `docs/evaluation_report.md`.
