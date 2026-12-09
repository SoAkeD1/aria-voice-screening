"""Compare a candidate's logistics answers with the role's rules (HR criteria doc, section A).

Logistics are NEVER scored. Each item becomes a flag that HR sees next to the score:
aligned / not_aligned / conditional / not_confirmed / not_applicable.
A missing answer is `not_confirmed`, never `not_aligned`.
"""

from typing import Literal

from pydantic import BaseModel

from core.models import LogisticsStatus as L
from core.roles import LogisticsRules

Answer = Literal["yes", "no", "conditional"]


class LogisticsFacts(BaseModel):
    """What the candidate confirmed during the call. None = not answered or unclear."""

    experience_months: int | None = None
    city: str | None = None
    relocation: Answer | None = None  # only asked if they are not in the office city
    accepts_office_days: Answer | None = None
    expected_ctc_lpa_min: float | None = None
    expected_ctc_lpa_max: float | None = None
    ctc_flexible: bool | None = None
    notice_days: int | None = None
    early_release: Answer | None = None
    joining_days: int | None = None
    role_interest: str | None = None


class Flag(BaseModel):
    status: L
    note: str


def _experience(f: LogisticsFacts, r: LogisticsRules) -> Flag:
    m, lo, hi = f.experience_months, r.experience_months.min, r.experience_months.max
    if m is None:
        return Flag(status=L.NOT_CONFIRMED, note="Experience not confirmed.")
    if m < lo:
        return Flag(status=L.NOT_ALIGNED, note=f"{m} months, below the {lo:g} month minimum.")
    if m > hi:
        return Flag(
            status=L.CONDITIONAL, note=f"{m} months, above the {hi:g} month range; HR to review."
        )
    return Flag(status=L.ALIGNED, note=f"{m} months of experience.")


def _location(f: LogisticsFacts, r: LogisticsRules) -> Flag:
    if r.work_mode == "remote":
        return Flag(status=L.NOT_APPLICABLE, note="Remote role.")
    if not f.city:
        return Flag(status=L.NOT_CONFIRMED, note="Location not confirmed.")
    if f.city.strip().casefold() == r.office_city.casefold():
        return Flag(status=L.ALIGNED, note=f"Based in {r.office_city}.")
    status = {"yes": L.ALIGNED, "conditional": L.CONDITIONAL, "no": L.NOT_ALIGNED}.get(
        f.relocation or "", L.NOT_CONFIRMED
    )
    word = {
        "yes": "will relocate",
        "conditional": "may relocate, with conditions",
        "no": "will not relocate",
    }
    return Flag(
        status=status,
        note=f"Based in {f.city}; {word.get(f.relocation or '', 'relocation not confirmed')}.",
    )


def _office_days(f: LogisticsFacts, r: LogisticsRules) -> Flag:
    if r.work_mode == "remote" or r.office_days_per_week == 0:
        return Flag(status=L.NOT_APPLICABLE, note="No office days required.")
    days = f"{r.office_days_per_week} office days a week"
    return {
        "yes": Flag(status=L.ALIGNED, note=f"Accepts {days}."),
        "conditional": Flag(status=L.CONDITIONAL, note=f"Accepts {days} with constraints."),
        "no": Flag(status=L.NOT_ALIGNED, note=f"Does not accept {days}."),
    }.get(
        f.accepts_office_days or "",
        Flag(status=L.NOT_CONFIRMED, note=f"{days.capitalize()} not confirmed."),
    )


def _ctc(f: LogisticsFacts, r: LogisticsRules) -> Flag:
    lo = f.expected_ctc_lpa_min
    hi = f.expected_ctc_lpa_max if f.expected_ctc_lpa_max is not None else lo
    cap = r.ctc_lpa.max
    if lo is None:
        return Flag(status=L.NOT_CONFIRMED, note="Expected CTC not confirmed.")
    asked = f"{lo:g} LPA" if lo == hi else f"{lo:g} to {hi:g} LPA"
    if hi <= cap:
        return Flag(status=L.ALIGNED, note=f"Expects {asked}; within the {cap:g} LPA cap.")
    if lo <= cap or f.ctc_flexible:
        return Flag(
            status=L.CONDITIONAL,
            note=f"Expects {asked}; partly above the {cap:g} LPA cap or flexible.",
        )
    return Flag(status=L.NOT_ALIGNED, note=f"Expects {asked}; above the {cap:g} LPA cap.")


def _notice(f: LogisticsFacts, r: LogisticsRules) -> Flag:
    d, limit = f.notice_days, r.notice_period_max_days
    if d is None:
        return Flag(status=L.NOT_CONFIRMED, note="Notice period not confirmed.")
    if d <= limit:
        return Flag(status=L.ALIGNED, note=f"{d}-day notice period.")
    if f.early_release == "yes":
        return Flag(status=L.ALIGNED, note=f"{d}-day notice, early release confirmed.")
    if f.early_release == "conditional":
        return Flag(
            status=L.CONDITIONAL, note=f"{d}-day notice, early release possible but not confirmed."
        )
    return Flag(status=L.NOT_ALIGNED, note=f"{d}-day notice, over the {limit}-day limit.")


def _joining(f: LogisticsFacts, r: LogisticsRules) -> Flag:
    d, limit = f.joining_days, r.joining_within_days
    if d is None:
        return Flag(status=L.NOT_CONFIRMED, note="Joining date not confirmed.")
    if d <= limit:
        return Flag(status=L.ALIGNED, note=f"Can join in {d} days.")
    return Flag(status=L.NOT_ALIGNED, note=f"Can join in {d} days; later than {limit} days.")


def _interest(f: LogisticsFacts, r: LogisticsRules) -> Flag:
    # Recorded as a note for HR; there is no rule to compare against.
    return Flag(status=L.NOT_APPLICABLE, note=f.role_interest or "Not discussed.")


CHECKS = {
    "H01": _experience,
    "H02": _location,
    "H03": _office_days,
    "H04": _ctc,
    "H05": _notice,
    "H06": _joining,
    "H07": _interest,
}


def evaluate_logistics(facts: LogisticsFacts, rules: LogisticsRules) -> dict[str, Flag]:
    return {cid: check(facts, rules) for cid, check in CHECKS.items()}
