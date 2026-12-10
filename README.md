# Aria: autonomous voice AI screening agent

When someone applies, Aria, an AI assistant, reads their resume, holds a 7–8 minute voice
interview in the browser, rates the answers against a fixed rubric with quotes as evidence, and
puts the candidate in a ranked shortlist for the hiring team. **Aria never rejects anyone: a
person makes every decision.**

```mermaid
flowchart LR
    A["Apply<br/>form, resume, consent"] --> B["Prepare<br/>read resume,<br/>plan questions"]
    B --> C["Voice call<br/>6 phases, 7-8 min"]
    C --> D["Score<br/>rubric ratings<br/>with quotes"]
    D --> E["Rank<br/>shortlist for HR"]
    E --> F(["A person decides"])
```

More detail: [docs/architecture.md](docs/architecture.md).

## What it does

- **Apply:** form plus resume (PDF/DOCX, checked for type, size and hidden text), with consent.
  Resume text is treated as untrusted data.
- **Interview:** six phases. Questions come from the candidate's own resume. Aria says she is an
  AI, asks before recording, can be interrupted, waits for unfinished answers, handles silence,
  dropped connections (rejoin within 10 minutes) and a 12-minute limit.
- **Score:** each competency is rated 3 times and the median is kept. Every rating must quote
  the candidate's own words, checked in code. Names, colleges and cities are hidden from the
  scorer. Too little evidence means "needs review", not a low score. Logistics (notice, CTC,
  location) are flags and never change the score.
- **HR dashboard:** login, ranked list with a separate needs-review section, filters, candidate
  page with click-a-quote-to-hear-it, rating changes and decisions with reasons (all logged),
  CSV export, webhook, and **delete this candidate**.
- **Privacy and safety:** recording only after a spoken yes, private recordings behind
  30-minute signed links, automatic deletion after `RETENTION_DAYS`, rate limits, a daily call
  budget, a plain-language [privacy notice](web/app/privacy/page.tsx) at `/privacy`.

## Run it locally (Windows)

Needs Node 20.9+, [uv](https://docs.astral.sh/uv/) and, for voice calls, WSL Ubuntu.

```powershell
npm run setup
copy .env.example .env
```

Fill in `.env` using [docs/accounts.md](docs/accounts.md) (LiveKit and Gemini keys; every
variable is explained in `.env.example`). Then:

```powershell
npm run check
```

```powershell
npm run dev
```

This starts the API (http://localhost:8000), the job worker and the web app
(http://localhost:3000). For voice calls, also start the voice agent in WSL; see
[agent/README.md](agent/README.md).

- Apply: http://localhost:3000/apply
- HR dashboard: http://localhost:3000/hr. Set up a login first:
  [docs/phase7_how_to_test.md](docs/phase7_how_to_test.md)
- Demo data: set `DEMO_MODE=true` (or run `uv run python -m core.demo`) for four sample
  candidates, labelled "(demo)". Remove them with `uv run python -m core.demo --remove`.

Deploy: one Oracle free VM, see [docs/deploy_oracle.md](docs/deploy_oracle.md).

Checks: `npm run test` (Python tests), `npm run lint`, and in `web/`: `npx tsc --noEmit -p .`.

## Screenshots

Demo data (`DEMO_MODE=true`), not real people.

| Ranked list for HR | One candidate: summary, logistics flags, transcript |
|---|---|
| ![Ranked candidates with a separate needs-review box](docs/screenshots/hr_ranked_list.jpg) | ![Candidate page](docs/screenshots/hr_candidate.jpg) |
| **Every rating quotes the candidate** (click a quote to hear it) | **Application form** |
| ![Competency ratings with quoted evidence](docs/screenshots/hr_ratings_evidence.jpg) | ![Application form](docs/screenshots/apply_form.jpg) |

## Results so far

| What | Result |
|---|---|
| Voice reply delay (end of speech to Aria's voice) | median 1.51 s, 95th percentile 2.10 s ([docs/phase4_latency.md](docs/phase4_latency.md)) |
| Dropped call | rejoined the same room in 6.8 s; Aria repeated the open question |
| Automated tests | 230 passing |
| Cost per interview | about $0.23 to $0.30 (₹20 to ₹26) with paid Gemini ([docs/cost_per_interview.md](docs/cost_per_interview.md)) |
| Scoring accuracy against human ratings | Phase 8: set up, waiting for hand scores ([docs/evaluation_report.md](docs/evaluation_report.md)) |

## Limitations

- **Scoring accuracy has not been measured against people yet** (Phase 8). Until then, treat
  scores as a sorting aid, not a judgement.
- The free Gemini tier allows about 20 scoring requests a day per Google project, about 4
  scored calls a day.
- **Gemini's free tier may use submitted content to improve Google's products.** Before real
  candidates, use a billed Google project or a provider with a no-training agreement.
- Data is a folder of JSON files on one machine; the Postgres store is not built. The API,
  worker and voice agent must run on the same machine ([docs/deploy_options.md](docs/deploy_options.md)).
- Rate limits are counted in memory by one API process.
- English only. Speech-to-text accuracy for Indian accents has not been compared across
  providers yet.
- Browser calls only; phone calls are optional Phase 10.

## India's DPDP Act: points for a lawyer to review

This project does not claim compliance. Points that need legal review before real use:
the consent wording and whether it is specific and informed enough; the notice in English only;
the retention period; how candidates request access, correction and deletion (the delete action
exists, the request process does not); transfer of personal data to AI providers outside India;
breach notification; whether automated scoring needs extra safeguards; and who the Data
Fiduciary and grievance officer are.

## Project map

| Folder | What |
|---|---|
| `core/` | Interview brain, scoring, dashboard logic, privacy, data store. No web or LiveKit code. |
| `api/` | FastAPI routes, HR routes, limits, job worker |
| `agent/` | LiveKit voice agent |
| `web/` | Next.js pages: apply, status, call, privacy, HR dashboard |
| `roles/` | Role config and approved rubric (YAML) |
| `evals/` | Test bots, latency report, scoring samples |
| `docs/` | Architecture, how-to-test guides, results, hosting comparison, demo script |
