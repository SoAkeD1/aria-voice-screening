# Aria: autonomous voice AI screening agent

Aria runs a 7-8 minute first-round voice interview when a candidate applies, scores it against a
rubric with quoted evidence, and puts the candidate in a ranked shortlist. A human makes every
decision.

Work in progress: see `STATUS.md`. Architecture: `docs/architecture.md`.

## Setup (Windows)

Needs Node 20.9+ and [uv](https://docs.astral.sh/uv/).

```powershell
npm run setup
copy .env.example .env
```

Fill in `.env` using `docs/accounts.md`, then:

```powershell
npm run check
npm run dev
```

API: http://localhost:8000/health · Web: http://localhost:3000

Other commands: `npm run test`, `npm run lint`, `npm run format`.
