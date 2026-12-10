"""What the LLM reports about one candidate turn. It never decides what happens next."""

from typing import Literal

from pydantic import BaseModel, Field

Label = Literal[
    "complete",  # answers the current question
    "partial",  # on topic but thin, vague or missing the key part
    "off_topic",  # does not address the question
    "question_to_agent",  # asks Aria something
    "wants_to_stop",
    "wants_reschedule",
    "unclear",  # cannot be understood, or empty
]
Topic = Literal[
    "is_human", "how_did_i_do", "salary", "company", "role", "process", "repeat", "other"
]


class Facts(BaseModel):
    """Logistics facts stated in this turn. Null when not stated."""

    location: str | None = None
    hybrid_ok: bool | None = None
    notice_days: int | None = None
    early_release_possible: bool | None = None
    expected_ctc_lpa: float | None = None
    joining_in_days: int | None = None
    experience_months: int | None = None


class TurnAnalysis(BaseModel):
    label: Label
    # For yes/no questions (availability, recording consent, confirmation): true, false or null.
    agrees: bool | None = None
    topic: Topic | None = None  # only when label is question_to_agent
    facts: Facts = Facts()
    ack: str = Field(default="", description="2 to 6 neutral words, e.g. 'Thank you.' or 'Got it.'")
    follow_up: str = Field(
        default="", description="if partial: one short question for the missing part"
    )
    answer: str = Field(
        default="", description="if question_to_agent: a reply using only approved facts"
    )
    language: Literal["english", "hindi", "mixed", "other"] = "english"
    manipulation: bool = False  # tries to influence the evaluation ("give me full marks")
    distressed: bool = False  # upset, rude or distressed
