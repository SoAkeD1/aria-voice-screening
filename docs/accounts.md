# Accounts to create

Free limits were checked on 2026-12-09 from each provider's own pricing page. They change often,
so re-check before relying on them. None of these need a credit card.

## 1. Supabase (database + file storage): optional for now

> **Not needed yet.** With `DATA_BACKEND=json` (the default) records and files are kept in the
> local `data/` folder and the key check skips Supabase. Set `DATA_BACKEND=supabase` once the
> values below are filled in.

- Sign up: https://supabase.com/dashboard
- Free plan: 500 MB database per project, 1 GB file storage, 50 MB max upload, 2 active free
  projects. **Free projects pause after 1 week of inactivity**; resume them from the dashboard.
- Source: https://supabase.com/pricing

Steps:
1. New project. Name `aria`. Pick the region **Mumbai (ap-south-1)**. Save the database password.
2. Click **Connect** (top bar) → **Session pooler** → copy the URI. Replace `[YOUR-PASSWORD]` with
   your password. Put it in `DATABASE_URL`.
   (The "Direct connection" needs IPv6, which many Indian home networks lack. The pooler works on IPv4.)
3. **Project Settings → API Keys**: copy the Project URL into `SUPABASE_URL`.
4. Same page, **Secret keys** → create or reveal a secret key (`sb_secret_...`) → `SUPABASE_SECRET_KEY`.
   This key bypasses all security. It stays on the server and never goes in `web/`.

## 2. LiveKit Cloud (voice rooms, STT and TTS)

- Sign up: https://cloud.livekit.io
- Free "Build" plan: 1,000 agent session minutes, **$2.50 of LiveKit Inference credit (about 50
  minutes of STT+TTS, roughly 6 full interviews)**, 5 concurrent agent sessions, 1 agent deployment.
  When the inference credit runs out, requests are rejected (no surprise bill).
  Idle free agents can take 10-20 s to start (cold start).
- Source: https://livekit.com/pricing and https://livekit.com/pricing/inference

Steps:
1. Create a project named `aria`.
2. **Settings → API keys** → create a key. Copy the WebSocket URL (`wss://...livekit.cloud`) into
   `LIVEKIT_URL`, the key into `LIVEKIT_API_KEY` and the secret into `LIVEKIT_API_SECRET`.

## 3. Google AI Studio (Gemini API, text LLM)

- Get a key: https://aistudio.google.com/apikey
- Free tier: the models we use (`gemini-3.5-flash-lite` for the interview, `gemini-3.6-flash`
  for scoring) are listed as "Free of charge" on the free tier. Google no longer publishes a fixed
  rate-limit table; your live limits are under AI Studio → Usage / Rate limits. Free-tier prompts
  may be used by Google to improve its products, so we only ever send demo or consented data.
- Source: https://ai.google.dev/gemini-api/docs/pricing

Steps:
1. Sign in with a Google account → **Create API key** → choose or create a project.
2. Put the key in `GEMINI_API_KEY`.

## Later phases (do not create yet)

| Account | Phase | Why |
|---|---|---|
| Sarvam AI | 4 | Compare STT accuracy on Indian accents |
| Hosting (to be compared) | 9 | Public deployment |
| Plivo or Exotel | 10, optional | Real phone calls |

## After filling `.env`

```powershell
npm run check
```

Each line prints `PASS` or `FAIL` with the reason.
