"""Compare two speech-to-text providers on the 15 recorded clips.

    # in WSL (the LiveKit side needs it on this PC):
    UV_PROJECT_ENVIRONMENT=$HOME/aria-venv uv run python -m evals.stt_compare

Providers: LiveKit Inference (STT_MODEL, default Deepgram Nova-3 en-IN, with the same keyword
hints the voice agent uses) and Sarvam saaras:v4 (REST, with keyterms). Writes word error rate
and technical-term accuracy per clip to docs/phase4_stt.md and evals/results/phase4_stt.json.
Cost: about 3 minutes of audio per provider (well under $0.05 and Rs 2).
"""

import asyncio
import json
import os
import re
import wave
from pathlib import Path

import httpx

from core.config import get_settings
from core.voice import BASE_KEYTERMS

ROOT = Path(__file__).resolve().parents[1]
CLIPS = ROOT / "evals" / "stt_clips"
OUT_JSON = ROOT / "evals" / "results" / "phase4_stt.json"
OUT_MD = ROOT / "docs" / "phase4_stt.md"
SARVAM_URL = "https://api.sarvam.ai/speech-to-text"
NUMBERS = {
    "thirty": "30", "eighteen": "18", "forty": "40", "five": "5", "eleven": "11", "four": "4",
    "forty five": "45",
}  # fmt: skip


def normalise(text: str) -> list[str]:
    t = text.lower().replace("-", " ")
    t = re.sub(r"[^a-z0-9 ]+", " ", t)
    for word, digit in sorted(NUMBERS.items(), key=lambda kv: -len(kv[0])):
        t = re.sub(rf"\b{word}\b", digit, t)
    return t.split()


def wer(ref: str, hyp: str) -> float:
    r, h = normalise(ref), normalise(hyp)
    d = list(range(len(h) + 1))
    for i in range(1, len(r) + 1):
        prev, d[0] = d[0], i
        for j in range(1, len(h) + 1):
            cur = min(d[j] + 1, d[j - 1] + 1, prev + (r[i - 1] != h[j - 1]))
            prev, d[j] = d[j], cur
    return d[len(h)] / max(1, len(r))


def term_hits(terms: list[str], hyp: str) -> int:
    h = " " + " ".join(normalise(hyp)) + " "
    squashed = h.replace(" ", "")
    hits = 0
    for term in terms:
        n = " ".join(normalise(term))
        if f" {n} " in h or n.replace(" ", "") in squashed:
            hits += 1
    return hits


def hints(refs: list[dict]) -> list[str]:
    """The same kind of hints the agent sends: names, resume words, base list. Not the answers:
    sentence text is never passed, only terms that a resume or role would contain."""
    out: list[str] = []
    for r in refs:
        for t in r["terms"]:
            if t not in out:
                out.append(t)
    for t in BASE_KEYTERMS:
        if t not in out:
            out.append(t)
    return out[:50]


async def livekit_transcribe(path: Path, terms: list[str]) -> str:
    import aiohttp
    from livekit import rtc
    from livekit.agents import inference, stt

    s = get_settings()
    extra = {"keyterm": terms} if s.stt_model.startswith("deepgram/nova-3") else {}
    with wave.open(str(path)) as w:
        rate, data = w.getframerate(), w.readframes(w.getnframes())
    async with aiohttp.ClientSession() as http:
        engine = inference.STT(
            s.stt_model, language=s.stt_language, extra_kwargs=extra, http_session=http
        )
        stream = engine.stream()
        step = rate // 50 * 2  # 20 ms of 16-bit mono
        for i in range(0, len(data), step):
            chunk = data[i : i + step]
            stream.push_frame(rtc.AudioFrame(chunk, rate, 1, len(chunk) // 2))
        silence = b"\0" * step
        for _ in range(50):  # 1 s of quiet so the provider finalises
            stream.push_frame(rtc.AudioFrame(silence, rate, 1, len(silence) // 2))
        stream.end_input()
        parts = []
        async for ev in stream:
            if ev.type == stt.SpeechEventType.FINAL_TRANSCRIPT and ev.alternatives:
                parts.append(ev.alternatives[0].text)
        await stream.aclose()
    return " ".join(p.strip() for p in parts if p.strip())


def sarvam_transcribe(path: Path, terms: list[str], key: str) -> str:
    with path.open("rb") as f:
        res = httpx.post(
            SARVAM_URL,
            headers={"api-subscription-key": key},
            files={"file": (path.name, f, "audio/wav")},
            data={
                "model": "saaras:v4",
                "mode": "transcribe",
                "language_code": "en-IN",
                "keyterms": json.dumps(terms),
            },  # fmt: skip
            timeout=60,
        )
    res.raise_for_status()
    return res.json().get("transcript", "")


def main() -> None:
    s = get_settings()
    for name, value in (("LIVEKIT_URL", s.livekit_url), ("LIVEKIT_API_KEY", s.livekit_api_key),
                        ("LIVEKIT_API_SECRET", s.livekit_api_secret)):  # fmt: skip
        if value:
            os.environ.setdefault(name, value)
    refs = json.loads((CLIPS / "references.json").read_text(encoding="utf-8"))
    refs = [r for r in refs if (CLIPS / f"clip_{r['id']}.wav").exists()]
    if not refs:
        raise SystemExit("No clips yet. Record them first: uv run python -m evals.record_clips")
    terms = hints(refs)
    providers = {f"LiveKit {s.stt_model} ({s.stt_language})": "livekit"}
    if s.sarvam_api_key:
        providers["Sarvam saaras:v4 (en-IN)"] = "sarvam"
    else:
        print("SARVAM_API_KEY is empty: comparing LiveKit only.")
    rows = []
    for r in refs:
        path = CLIPS / f"clip_{r['id']}.wav"
        row = {"id": r["id"], "reference": r["text"], "terms": r["terms"], "results": {}}
        for label, kind in providers.items():
            try:
                if kind == "livekit":
                    hyp = asyncio.run(livekit_transcribe(path, terms))
                else:
                    hyp = sarvam_transcribe(path, terms, s.sarvam_api_key)
                row["results"][label] = {
                    "text": hyp, "wer": round(wer(r["text"], hyp), 3),
                    "terms_hit": term_hits(r["terms"], hyp),
                }  # fmt: skip
            except Exception as exc:  # report, do not hide
                row["results"][label] = {"error": f"{type(exc).__name__}: {str(exc)[:200]}"}
            print(r["id"], label, row["results"][label])
        rows.append(row)
    OUT_JSON.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    write_report(rows, list(providers))
    print(f"wrote {OUT_MD.relative_to(ROOT)}")


def write_report(rows: list[dict], labels: list[str]) -> None:
    total_terms = sum(len(r["terms"]) for r in rows)
    lines = ["# Phase 4: speech-to-text comparison", "",
             f"{len(rows)} clips recorded by the project owner (Indian English, technical words and "
             "Indian names). Lower WER is better. Generated by `evals/stt_compare.py`; do not edit by hand.", "",
             "| Provider | Mean WER | Technical terms correct | Errors |", "|---|---|---|---|"]  # fmt: skip
    best = None
    for label in labels:
        ok = [r["results"][label] for r in rows if "wer" in r["results"].get(label, {})]
        errors = len(rows) - len(ok)
        mean = sum(x["wer"] for x in ok) / len(ok) if ok else None
        hits = sum(x["terms_hit"] for x in ok)
        lines.append(
            f"| {label} | {mean:.1%} | {hits}/{total_terms} ({hits / total_terms:.0%}) | {errors} |"
            if mean is not None
            else f"| {label} | - | - | {errors} |"
        )
        if mean is not None and (best is None or (hits, -mean) > (best[1], -best[2])):
            best = (label, hits, mean)
    lines += [
        "",
        f"**Choice:** {best[0]} (most technical terms right, then lowest WER)." if best else "",
        "",
    ]
    lines += ["## Per clip", "", "| Clip | Reference | " + " | ".join(labels) + " |",
              "|---|---|" + "---|" * len(labels)]  # fmt: skip
    for r in rows:
        cells = []
        for label in labels:
            x = r["results"].get(label, {})
            cells.append(f"{x['wer']:.0%} WER, {x['terms_hit']}/{len(r['terms'])} terms: {x['text']}"
                         if "wer" in x else x.get("error", "-"))  # fmt: skip
        lines.append(
            f"| {r['id']} | {r['reference']} | "
            + " | ".join(c.replace("|", "/") for c in cells)
            + " |"
        )
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
