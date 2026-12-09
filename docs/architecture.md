# Architecture

> **Current setup (2026-12-09):** records and files are kept as local JSON files in `data/`
> (`DATA_BACKEND=json`) until Supabase is set up. Wherever the diagrams say Supabase, read
> "local `data/` folder" for now. Only the store changes; the flow is the same.

Five views, from simplest to most detailed:

1. [The big picture](#1-the-big-picture): what happens, in five steps.
2. [Who runs what](#2-who-runs-what): the four programs and the cloud services.
3. [One application, step by step](#3-one-application-step-by-step): who calls whom, in order.
4. [One live turn](#4-one-live-turn-inside-the-call): what happens between the candidate speaking and Aria replying.
5. [Data and privacy](#5-data-and-privacy): where personal data lives and who can see it.

## 1. The big picture

```mermaid
flowchart LR
    A["1 · Apply<br/>form + resume<br/>+ consent"] --> B["2 · Prepare<br/>read resume,<br/>plan questions"]
    B --> C["3 · Voice call<br/>Aria asks,<br/>6 phases, 7-8 min"]
    C --> D["4 · Score<br/>rubric ratings<br/>with quotes"]
    D --> E["5 · Rank<br/>shortlist<br/>for HR"]
    E --> F(["A human decides"])

    style F fill:#e8f5e9,stroke:#2e7d32
```

No human is needed from step 1 to step 5. Aria ranks and explains; she never rejects anyone.

## 2. Who runs what

```mermaid
flowchart LR
    subgraph People["In the browser"]
        CAND["Candidate"]
        HR["HR"]
    end

    subgraph Ours["Our code"]
        WEB["web/<br/>Next.js pages"]
        API["api/<br/>FastAPI + job worker"]
        AGENT["agent/<br/>voice worker"]
        CORE[["core/<br/>interview brain + scorer"]]
    end

    subgraph Cloud["Cloud services (free tiers)"]
        SB[("Supabase<br/>Postgres + Storage")]
        LK["LiveKit Cloud<br/>audio room, STT, TTS"]
        GEM["Gemini<br/>text LLM"]
    end

    CAND --> WEB
    HR --> WEB
    WEB --> API
    CAND <-. "live audio" .-> LK
    AGENT <-. "live audio" .-> LK
    API --> SB
    AGENT --> SB
    API --> CORE
    AGENT --> CORE
    CORE --> GEM
```

The key idea: **`core/` is shared by the live call and the scoring job, and it has no web or
voice code.** That is why we can run a whole interview as text in a test, for free. A test fails
if anyone breaks this rule.

## 3. One application, step by step

```mermaid
sequenceDiagram
    autonumber
    actor Cand as Candidate
    participant Web as Web app
    participant API as API
    participant DB as Supabase
    participant Job as Job worker
    participant Agent as Voice agent
    participant LLM as Gemini
    actor HR

    Cand->>Web: Fill form, upload resume, tick consent
    Web->>API: Submit application
    API->>DB: Save resume (private), application, "prepare" job
    Job->>DB: Pick up the job
    Job->>LLM: Extract projects and skills, draft questions
    Job->>Job: Drop any fact not found word-for-word in the resume
    Job->>DB: Save question plan, status "ready"
    Web-->>Cand: "Incoming call from Aria"
    Cand->>Agent: Join the call (audio through LiveKit)
    Agent-->>Cand: Says she is an AI, asks consent to record
    Cand->>Agent: "Yes"
    loop Each turn, about 7-8 minutes
        Cand->>Agent: Answer
        Agent->>DB: Save the turn
        Agent-->>Cand: Next question
    end
    Agent->>DB: Call ended, add "score" job
    Job->>LLM: Rate each competency, with quotes (strong model)
    Job->>Job: Check every quote, compute weighted score
    Job->>DB: Save evaluation, status "scored"
    HR->>Web: Log in, open shortlist
    Web->>API: Ranked list
    HR->>API: Shortlist or not selected (logged)
```

## 4. One live turn inside the call

```mermaid
flowchart LR
    SPEAK(["Candidate speaks"]) --> STT["STT<br/>speech → text"]
    STT --> TURN{"Finished<br/>speaking?"}
    TURN -- "no, just pausing<br/>to think" --> SPEAK
    TURN -- yes --> SAVE["Save turn"]
    SAVE --> L1["LLM: classify answer<br/>complete / partial /<br/>off-topic / question ..."]
    L1 --> CODE{{"Code decides<br/>follow up · repeat · answer<br/>move on · close"}}
    CODE --> L2["LLM: word the reply<br/>one question, under 35 words"]
    L2 --> TTS["TTS<br/>text → speech"]
    TTS --> REPLY(["Aria speaks"])
    REPLY --> SPEAK
    SPEAK -. "interrupts" .-> STOP["Aria stops<br/>and listens"]

    style CODE fill:#fff3e0,stroke:#ef6c00
```

- **Code is in charge** (orange box). The state machine knows the phase, time left and follow-ups
  used. The LLM can never skip a phase or end the call on its own.
- The two LLM steps will be merged into one fast call where possible (Phase 3), because every call
  adds delay.
- **Target:** under 1.5 s (median) from the end of the candidate's speech to Aria's first sound.
  Each stage streams, so Aria starts speaking as soon as her first sentence is ready.

## 5. Data and privacy

```mermaid
flowchart LR
    subgraph Private["Private: server only, never sent to the browser in bulk"]
        PII["Name, email,<br/>phone, location"]
        RES["Resume file<br/>private bucket"]
        AUD["Call audio<br/>private bucket"]
        TR["Transcript<br/>Postgres"]
    end

    YES{"Spoken yes<br/>to recording?"} -- yes --> AUD
    YES -- no --> NOAUD["No audio saved,<br/>human follow-up"]

    TR --> RED["Remove name, gender,<br/>location, college"]
    RED --> SCORER["Scorer LLM"]
    SCORER --> EV["Ratings + quotes"]

    EV --> DASH["HR dashboard<br/>login required"]
    AUD -- "link that expires" --> DASH

    DEL["Delete candidate"] -. "removes all of it,<br/>plus ratings" .-> Private

    style NOAUD fill:#ffebee,stroke:#c62828
    style DASH fill:#e3f2fd,stroke:#1565c0
```

- **Recording starts only after a spoken yes.** If the candidate refuses, no audio file exists.
- **The scorer never sees who the candidate is.** It gets the transcript with identifying details
  removed, and it judges what was said, not how it sounded.
- **Candidates can never see scores.** Only logged-in HR can, including through direct API calls.
- **Keys stay on the server.** The browser only gets short-lived call tokens.
- **Free LLM tiers may use prompts to improve the provider's products**, so we only send demo data
  or data from people who agreed to it.
- Automatic deletion after a set period and the "delete candidate" action arrive in Phase 9.

## Why it is built this way

| Choice | Reason |
|---|---|
| Pipeline (STT → LLM → TTS), not speech-to-speech | Text at every step, so we can log, test and swap each part. |
| `core/` has no LiveKit or FastAPI imports | The interview runs in the terminal in tests. A test enforces this. |
| State machine controls phases; LLM only words replies | The LLM cannot skip a phase or end the call. |
| Scorer separate from interviewer | The call stays fast; scores can be recomputed later. |
| LLM rates 1-5, plain Python computes totals | Arithmetic is exact and testable; the LLM only judges. |
| Jobs table in Postgres, one worker | No Redis or Celery to run, explain or pay for. |
| Every provider chosen in `.env` | Swapping STT, LLM or TTS is a config change. |

## Ports in development

| Program | Command | Address |
|---|---|---|
| API | `uv run python -m uvicorn api.main:app --reload` | http://localhost:8000 |
| Web | `npm --prefix web run dev` | http://localhost:3000 |
| Job worker | added in Phase 2 | none |
| Voice agent | added in Phase 4 | connects out to LiveKit Cloud |

`npm run dev` starts everything that exists so far.
