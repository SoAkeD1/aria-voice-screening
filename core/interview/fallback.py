"""Used only when the turn-analysis LLM cannot be reached: a plain keyword reading of the reply.

It is deliberately simple. For yes/no questions it looks for clear yes or no words (English and
common Hindi). For open questions, any reply that is not just filler ("hmm", "what?") counts as an
answer, so Aria moves on instead of asking again. It never extracts facts or answers questions.
"""

import re

from core.interview.analysis import TurnAnalysis

YES = r"\b(yes|yeah|yep|yup|sure|okay|ok|fine|alright|of course|go ahead|absolutely|definitely|please do|haan|ha|ji|theek hai|chalega)\b"
NO = r"\b(no|nope|not now|not okay|don'?t|do not|can'?t|cannot|nahi|nahin|mat)\b"
STOP = r"\b(stop|end the call|hang up|bye)\b"
FILLER = {
    "hmm",
    "hm",
    "uh",
    "um",
    "umm",
    "er",
    "what",
    "sorry",
    "pardon",
    "huh",
    "eh",
    "haan?",
    "kya",
}
LATER = r"\b(later|busy|another time|call me back|in a meeting|driving)\b"
# Phrases that contain "no" or "don't" but mean yes or "fine": removed before the yes/no check.
NOT_A_NO = r"\b(no problem|no issues?|no worries|not a problem|don'?t worry|why not|koi baat nahi|koi problem nahi)\b"


def fallback_analysis(text: str, question_kind: str) -> TurnAnalysis:
    t = text.lower()
    words = len(t.split())
    later = re.search(LATER, t)
    if question_kind in ("yes_no", "confirm"):
        # A clear yes or no wins: "later" inside a long yes ("I can do that later") is not a request.
        plain = re.sub(NOT_A_NO, " ", t)
        no, yes = re.search(NO, plain), re.search(YES, plain)
        if yes and not no:
            return TurnAnalysis(label="complete", agrees=True)
        if no and not yes:
            if later:
                return TurnAnalysis(label="wants_reschedule", agrees=False)
            return TurnAnalysis(label="complete", agrees=False)
        if later and words <= 12:
            return TurnAnalysis(label="wants_reschedule", agrees=False)
        return TurnAnalysis(label="unclear")
    if words <= 12:
        if later:
            return TurnAnalysis(label="wants_reschedule", agrees=False)
        if re.search(STOP, t):
            return TurnAnalysis(label="wants_to_stop")
    # Short answers are normal ("Thirty days."); only filler or a bare "what?" is unclear.
    tokens = re.findall(r"[a-z?']+", t)
    if not tokens or all(w.strip("?") in FILLER for w in tokens):
        return TurnAnalysis(label="unclear")
    return TurnAnalysis(label="complete")
