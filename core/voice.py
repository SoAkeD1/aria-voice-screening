"""Voice helpers that need no LiveKit: STT keyword hints, silence timing and latency figures.

Kept in core/ so they can be tested offline. The LiveKit worker in agent/ uses them.
"""

import re
import statistics
from dataclasses import dataclass, field

# Technical words an Indian AI-engineering candidate is likely to say, which speech-to-text
# often gets wrong. Role skills and resume words are added per call.
BASE_KEYTERMS = [
    "RAG", "BM25", "LangChain", "LlamaIndex", "FAISS", "Pinecone", "Chroma", "embeddings",
    "vector database", "reranker", "fine-tuning", "LoRA", "prompt engineering", "FastAPI",
    "Flask", "Django", "PostgreSQL", "MongoDB", "Redis", "Kubernetes", "Docker", "AWS", "GCP",
    "Azure", "PyTorch", "TensorFlow", "Hugging Face", "OpenAI", "Gemini", "LLM", "GPT", "CTC",
    "LPA", "notice period", "Hinjawadi", "Pune",
]  # fmt: skip
MAX_KEYTERMS = 50  # providers cap the list; Deepgram and Sarvam both handle 50
_WORD = re.compile(r"\b(?:[A-Z][A-Za-z0-9+#.-]{1,24}|[A-Za-z]+[0-9][A-Za-z0-9]*)\b")
_COMMON = {"The", "This", "That", "And", "For", "With", "From", "Built", "Led", "Used", "Our"}


def keyterms(role_skills: list[str], plan: dict | None, first_name: str = "") -> list[str]:
    """Words to bias speech-to-text toward: the candidate's name, project titles and the
    capitalised or alphanumeric words in the resume sentences the questions quote, then role
    skills and the base list. Resume text is untrusted, so only short word tokens are taken."""
    out: list[str] = []

    def add(term: str) -> None:
        term = term.strip()
        if 1 < len(term) <= 40 and term.lower() not in {t.lower() for t in out}:
            out.append(term)

    if first_name:
        add(first_name)
    for key in ("main_project", "backup_project"):
        project = (plan or {}).get(key) or {}
        if project.get("title"):
            add(str(project["title"])[:40])
        for sentence_key in ("source_sentence", "result_sentence"):
            for w in _WORD.findall(str(project.get(sentence_key) or "")):
                if w not in _COMMON:
                    add(w)
    for skill in role_skills:
        for part in re.split(r"\s+or\s+|,", skill):
            add(part)
    for term in BASE_KEYTERMS:
        add(term)
    return out[:MAX_KEYTERMS]


@dataclass
class SilencePlan:
    """When the candidate is quiet after Aria finishes speaking: a gentle check at about 8 s,
    the question repeated at about 16 s, then move on or close at about 30 s (the controller
    decides which). Times are seconds since Aria stopped speaking."""

    gentle_s: float = 8.0
    repeat_s: float = 16.0
    final_s: float = 30.0

    def steps(self) -> list[tuple[float, str]]:
        return [(self.gentle_s, "gentle"), (self.repeat_s, "repeat"), (self.final_s, "final")]


@dataclass
class TurnLatency:
    """One candidate turn, in seconds. `reply_s` is end of speech to Aria's first audio."""

    transcript_s: float | None = None  # end of speech -> final transcript
    end_of_turn_s: float | None = None  # end of speech -> turn judged complete
    brain_s: float | None = None  # controller + LLM time for the reply text
    tts_first_audio_s: float | None = None  # text sent -> first audio from TTS
    reply_s: float | None = None  # end of speech -> Aria audible
    extra: dict = field(default_factory=dict)


def percentile(values: list[float], pct: float) -> float | None:
    if not values:
        return None
    if len(values) == 1:
        return values[0]
    ordered = sorted(values)
    k = (len(ordered) - 1) * pct / 100
    lo, hi = int(k), min(int(k) + 1, len(ordered) - 1)
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (k - lo)


def summarise(turns: list[dict]) -> dict[str, dict[str, float | None]]:
    """Median and 95th percentile of each latency stage over logged turns."""
    stages = ["transcript_s", "end_of_turn_s", "brain_s", "tts_first_audio_s", "reply_s"]
    out = {}
    for s in stages:
        vals = [t[s] for t in turns if isinstance(t.get(s), int | float)]
        out[s] = {
            "n": len(vals),
            "median": statistics.median(vals) if vals else None,
            "p95": percentile(vals, 95),
        }
    return out


# --------------------------------------------------------------------------- unfinished answers

# Speech-to-text adds a full stop at every pause, so "...because our answers kept missing." looks
# finished to the turn detector. Words a sentence rarely ends on tell us the speaker is thinking.
CONTINUATION_WORDS = frozenset(
    [
        "and",
        "but",
        "because",
        "so",
        "or",
        "the",
        "a",
        "an",
        "to",
        "of",
        "with",
        "in",
        "on",
        "for",
        "that",
        "which",
        "who",
        "my",
        "our",
        "their",
        "his",
        "her",
        "was",
        "were",
        "is",
        "are",
        "am",
        "be",
        "been",
        "kept",
        "like",
        "um",
        "uh",
        "er",
        "then",
        "when",
        "where",
        "if",
        "about",
        "into",
        "from",
        "by",
        "as",
        "than",
        "very",
        "really",
        "also",
        "just",
    ]
)
HOLD_S = 2.5  # extra wait after an answer that sounds unfinished


def sounds_unfinished(text: str, open_question: bool) -> bool:
    """True when an answer to an open question seems to stop mid-sentence."""
    words = re.findall(r"[a-z']+", text.lower())
    if not open_question or not words:
        return False
    last = words[-1]
    return last in CONTINUATION_WORDS or (len(words) < 15 and last.endswith("ing"))
