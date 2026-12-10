"""Rules for what Aria may say, checked in code on every line before it is spoken.

A line that breaks a rule is never spoken: the caller falls back to a fixed template.
"""

import re

from core.question_plan import ungrounded_terms

MAX_WORDS = 35
MAX_ACK_WORDS = 8

# Judging words. Aria acknowledges neutrally and never signals that an answer was good or right.
PRAISE = re.compile(
    r"\b(great|excellent|perfect|impressive|awesome|brilliant|fantastic|wonderful|amazing|"
    r"outstanding|superb|nice|well done|good (answer|job|point|example)|(that'?s|you'?re|is|was) correct|"
    r"correct answer|exactly right|"
    r"that'?s right|spot on|strong (answer|example)|love that)\b",
    re.IGNORECASE,
)
SYMBOLS = re.compile(r"[*#_`~|<>\[\]{}•\\/=+@&%$]|\n|^\s*-\s|\d")

ONES = [
    "zero",
    "one",
    "two",
    "three",
    "four",
    "five",
    "six",
    "seven",
    "eight",
    "nine",
    "ten",
    "eleven",
    "twelve",
    "thirteen",
    "fourteen",
    "fifteen",
    "sixteen",
    "seventeen",
    "eighteen",
    "nineteen",
]
TENS = ["_", "_", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]


def number_words(n: int) -> str:
    """Integers as spoken English, up to 999,999."""
    if n < 0:
        return "minus " + number_words(-n)
    if n < 20:
        return ONES[n]
    if n < 100:
        tens, ones = divmod(n, 10)
        return TENS[tens] + ("-" + ONES[ones] if ones else "")
    if n < 1000:
        hundreds, rest = divmod(n, 100)
        return ONES[hundreds] + " hundred" + (" and " + number_words(rest) if rest else "")
    thousands, rest = divmod(n, 1000)
    sep = " and " if 0 < rest < 100 else " "
    return number_words(thousands) + " thousand" + (sep + number_words(rest) if rest else "")


def amount_words(value: float) -> str:
    """18 -> 'eighteen', 12.5 -> 'twelve point five'."""
    whole = int(value)
    frac = round(value - whole, 2)
    if not frac:
        return number_words(whole)
    digits = f"{frac:.2f}".split(".")[1].rstrip("0")
    return number_words(whole) + " point " + " ".join(ONES[int(d)] for d in digits)


def speak_numbers(text: str) -> str:
    """Replace digits in a line with words, e.g. in a project title quoted from a resume."""

    def repl(m: re.Match) -> str:
        raw = m.group().replace(",", "")
        pct = raw.endswith("%")
        value = float(raw.rstrip("%"))
        return amount_words(value) + (" percent" if pct else "")

    return re.sub(r"\d[\d,]*(?:\.\d+)?%?", repl, text)


def check_line(text: str, allowed_text: str, *, max_words: int = MAX_WORDS) -> str | None:
    """Why a line must not be spoken, or None if it is fine."""
    if not text.strip():
        return "empty"
    if len(text.split()) > max_words:
        return f"longer than {max_words} words"
    if text.count("?") > 1:
        return "more than one question"
    if m := SYMBOLS.search(text):
        return f"contains a symbol or digit: {m.group()!r}"
    if m := PRAISE.search(text):
        return f"judges the answer: {m.group()!r}"
    missing = ungrounded_terms(text, allowed_text)
    if missing:
        return "states things not in the approved facts or the conversation: " + ", ".join(missing)
    return None


def check_ack(text: str) -> str | None:
    """An acknowledgement: a few neutral words, no question, nothing factual."""
    if not text.strip():
        return "empty"
    if "?" in text:
        return "an acknowledgement must not ask anything"
    return check_line(text, "", max_words=MAX_ACK_WORDS)


def one_question(text: str) -> bool:
    return text.count("?") <= 1
