# Cost per interview

Prices were read on 10 Dec 2026 from livekit.com/pricing, livekit.com/pricing/inference and
the Gemini API pricing page. Usage comes from the 7 completed voice test calls stored in
`data/` and from measuring the real scoring prompts. Check prices again before relying on this:
**Gemini 3.6 Flash prices double on 1 Jan 2027.**

## Measured usage

| What | Measured | Source |
|---|---|---|
| Call length | 5.3 to 5.6 min for full scripted calls (design target 7 to 8 min) | stored voice calls |
| Characters Aria speaks | about 2,550 per call (median) | stored transcripts |
| Candidate turns | about 25 per call | stored transcripts |
| Interview LLM requests | about 1 per candidate turn, about 1,000 tokens each | `core/interview/turn.py` |
| Preparation requests | 2 (resume reading, question plan) | Phase 2 |
| Scoring requests | 3 (one per scoring run), about 4,000 to 4,400 tokens of input each, plus 1 summary; more only when a quote has to be retried | measured on the Phase 8 transcripts |

## Cost of one interview

| Part | Model | Price | 5.5-min call | 8-min call |
|---|---|---|---|---|
| Speech-to-text | Deepgram Nova-3 (`en-IN`) via LiveKit Inference | $0.0048/min | $0.027 | $0.038 |
| Text-to-speech | Cartesia Sonic-3 via LiveKit Inference | $50 per 1M characters | $0.13 | $0.18 |
| Interview brain | gemini-3.5-flash-lite | $0.30 / $2.50 per 1M tokens in/out* | $0.01 | $0.02 |
| Preparation | gemini-3.5-flash-lite | same* | $0.01 | $0.01 |
| Scoring and summary | gemini-3.6-flash | $0.75 / $3.75 per 1M (until 31 Dec 2026) | $0.05 | $0.05 |
| Hosting | Oracle Always Free VM | $0 | $0 | $0 |
| **Total, paid Gemini** | | | **about $0.23** | **about $0.30** |
| **Total, free Gemini tier** | | | **about $0.16** | **about $0.22** |

\* The flash-lite prices could not be read word for word from the page (it was cut off), so
check them on the pricing page. From 1 Jan 2027 scoring costs about $0.10, which adds about
$0.05 per interview.

In rupees (at about ₹85 per dollar): roughly **₹14 to ₹26 per interview**. Voice is about 70%
of the cost, and text-to-speech is most of that.

## Free allowances

- **LiveKit Build plan (free):** $2.50 of inference credit a month, which is about 10 to 15
  interviews at the voice cost above. It also includes 5,000 WebRTC minutes. The agent runs on
  our own server, so the "agent session minutes" allowance (meant for agents hosted by LiveKit)
  doesn't apply. The page doesn't say what happens on Build after the credit is used. More
  calls than that need the paid Ship plan, billed at the model prices above.
- **Gemini free tier:** about 20 scoring requests a day for 3.6 Flash, which is about 5 scored
  interviews, and 500 a day for flash-lite. On the free tier Google may use the data to improve
  its products. **For real candidates, use a paid key**: interviews hold personal data.

## Settings that use these numbers

- `CALL_COST_USD` is the cost the daily budget assumes per call. Its default is now **0.25**
  (it was 0.15): the measured voice cost of a full 8-minute call is about 0.22.
- `DAILY_CALL_BUDGET_USD` (default 2.0) then allows 8 calls a day.

## What 100 interviews cost

About **$23 to $30** with paid Gemini (₹2,000 to ₹2,600). Add about $5 for scoring from January
2027. There is no fixed monthly cost while the Oracle free VM and the free LiveKit plan are used.
