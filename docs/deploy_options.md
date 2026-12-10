# Phase 9: where to host Aria (free options compared)

Checked against the providers' pages on 2026-12-10. Free tiers change often, so check the
linked page again before signing up.

## What has to run

| Part | Needs |
|---|---|
| Web app (Next.js) | Any Node host |
| API (FastAPI) | Always reachable; a sleeping API makes the first applicant wait a minute |
| Job worker | Runs all the time (plans, scoring, sweeps, retention purge) |
| Voice agent (LiveKit Agents) | Runs all the time and connects out to LiveKit Cloud. About 1–2 GB RAM for the voice models |
| Data | **Today one folder on disk (the JSON store), shared by the API, worker and agent** |

The last row decides most of this. All three Python parts read and write the same `data/`
folder, so **they must run on the same machine** until a Postgres store is written (the
`DATA_BACKEND=supabase` setting exists, but that store is not built). Free "web service"
platforms that sleep, reset their disk or run each part separately don't fit yet.

## Options

| Option | Cost | Sleeps? | Fits today? | Notes |
|---|---|---|---|---|
| **A. One free VM: Oracle Cloud Always Free (Arm)** | Free | No | **Yes** | Disk is kept. Allowance reported cut from 4 CPU / 24 GB to 2 CPU / 12 GB in mid-2026 (reports conflict); either is enough. Sign-up needs a card for identity, and free Arm capacity is sometimes "out of stock" in a region. Arm CPU: check the LiveKit wheels install (expected to). |
| **B. One small paid VM** (Hetzner, DigitalOcean, Lightsail…) | about $5–7 a month (check before buying) | No | **Yes** | Same setup as A, easier sign-up, x86. The reliable fallback. |
| C. Google Cloud free e2-micro | Free | No | No | 1 GB RAM is too little for the voice agent's models. |
| D. Render free web services + Vercel | Free | **Yes, after 15 min idle; about 1 min to wake** | No | Disk is wiped on restart or sleep, and free plans have no always-on background worker, so the job worker and voice agent can't run there. Would need the Postgres store first. |
| E. LiveKit Cloud agent hosting (voice agent only) | Free Build plan, hard monthly cap, 5 calls at once | No | Not yet | The agent would need the shared database (Postgres store) to save transcripts. Good later step. |
| Vercel Hobby (web app only) | Free | No | Possible | Hobby is for non-commercial use only. A demo is fine; a real company product needs Pro. |

## Recommendation

**Option A (or B if Oracle sign-up or capacity is a problem): everything on one VM.**

- The web app, API, worker and voice agent run side by side, as they do on your laptop.
- A small reverse proxy (Caddy) gives free automatic HTTPS. The web app and API share one
  domain (`/` → web, `/api` → API), so the HR login cookie is first-party and works in
  every browser, including Safari, which blocks cross-site cookies.
- A free domain is enough for a demo (for example a DuckDNS name).
- Nothing sleeps, so the first applicant of the day doesn't wait.

Step by step: [deploy_oracle.md](deploy_oracle.md). What I need from you: an Oracle Cloud account, and permission
for any paid step. I'll write the setup script and the Caddy file; you create the VM and paste
in the keys yourself.

## Before real candidates (not only a demo)

- **Gemini free tier and personal data.** Google's terms say content sent to the *unpaid*
  Gemini API may be used to improve Google's products and read by human reviewers. Resumes and
  interview answers are personal data. Before screening real people, use a Google project with
  billing turned on (paid usage is not used for product improvement), or another provider with
  a no-training agreement. Check the live terms page; it has changed several times.
- India's DPDP Act: see the list in the README. Have a lawyer review it; this project does not
  claim compliance.

## Sources

- [LiveKit quotas and limits](https://docs.livekit.io/deploy/admin/quotas-and-limits/),
  [LiveKit pricing](https://livekit.io/pricing),
  [LiveKit agent deployment](https://docs.livekit.io/deploy/agents/)
- [Render: deploy for free](https://render.com/docs/free)
- [Oracle Always Free resources](https://docs.oracle.com/iaas/Content/FreeTier/resourceref.htm),
  [InfoQ on the 2026 free tier change](https://infoq.com/news/2026/07/oracle-cloud-free-tier-limits/)
- [Vercel Hobby plan](https://vercel.com/docs/plans/hobby),
  [Vercel fair use](https://vercel.com/docs/limits/fair-use-guidelines)
- [Gemini API terms](https://ai.google.dev/gemini-api/terms),
  [Gemini data logging](https://ai.google.dev/gemini-api/docs/logs-policy)
