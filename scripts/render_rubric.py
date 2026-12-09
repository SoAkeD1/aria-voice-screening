"""Write docs/rubric_<role>.md, a readable version of a role config and its rubric, for HR review.

Run:  uv run python scripts/render_rubric.py [role_key]   (default: ai_engineer)

The YAML files are the source of truth; never edit the generated Markdown by hand.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.config import REPO_ROOT  # noqa: E402
from core.roles import load_role  # noqa: E402


def render(key: str) -> str:
    role = load_role(key)
    c, r = role.config, role.rubric
    w = c.competency_weights
    out: list[str] = []
    add = out.append

    add(f"# Rubric for review: {c.title} ({c.company.name}), `{r.version}`\n")
    add(
        f"> Generated from `roles/{key}.yaml` and `roles/{c.rubric.as_posix()}`. Do not edit by hand."
    )
    add(f"> Source: {r.source}.")
    if c.demo_values:
        add("> **Values marked (demo) are examples, not HR-approved rules.**")
    add("")

    add("## 1. How a score is calculated\n")
    add(
        "1. After the call, the scorer rates each competency **1 to 5, or NE (not evaluated)**, and quotes the transcript for every rating."
    )
    add(
        "2. Code converts each rating to 0-100: `(rating - 1) / 4 x 100`. So 1 = 0, 2 = 25, 3 = 50, 4 = 75, 5 = 100."
    )
    add(
        "3. The final score is the **weighted average over rated competencies only**. NE never counts as a low score."
    )
    add(
        f"4. **Coverage** = the share of total weight that was rated. Below **{c.coverage_threshold_pct}%**, there is no final score; the candidate goes to *needs review*."
    )
    add(
        "5. Logistics and personal-alignment notes are shown to HR as flags. They **never change the score**.\n"
    )

    add("## 2. Rating scale\n")
    add("| Rating | Meaning |\n|---|---|")
    for k, v in r.scale.items():
        add(f"| {'NE' if k == 'not_evaluated' else k} | {v} |")
    add("\n## 3. Rules the scorer must follow\n")
    for i, rule in enumerate(r.rules, 1):
        add(f"{i}. {rule}")

    add("\n## 4. Scored competencies (total 100)\n")
    add("| ID | Competency | Weight | Asked in phase |\n|---|---|---|---|")
    asked = {t: n for n, p in c.phases.items() for t in p.targets}
    for comp in r.competencies:
        add(f"| {comp.id} | {comp.name} | {w[comp.id]} | {asked.get(comp.id, '-')} |")
    add(f"| | **Total** | **{sum(w.values())}** | |\n")

    for comp in r.competencies:
        add(f"### {comp.id} {comp.name} (weight {w[comp.id]})\n")
        add("**What to look for** (sub-skill, share within this competency):\n")
        for s in comp.sub_skills:
            add(f"- {s.name} ({s.internal_pct}%): {s.look_for}")
        add("\n| Rating | Description |\n|---|---|")
        for lvl in range(1, 6):
            add(f"| {lvl} | {comp.levels[lvl]} |")
        add("\n**Example answers**\n")
        for lvl in (1, 3, 5):
            add(f'- **{lvl}:** "{comp.examples[lvl]}"')
        add("")

    add("## 5. Call plan: what each phase covers\n")
    add("| Phase | Name | Time | Targets |\n|---|---|---|---|")
    for n, p in sorted(c.phases.items()):
        add(
            f"| {n} | {p.name} | {p.budget_s} s | {', '.join(p.targets) or 'consent and availability'} |"
        )
    add(f"| | **Total** | **{c.total_budget_s} s** | |\n")
    add(
        f"Follow-ups: up to {c.follow_ups_for(3)} in phase 3, {c.max_follow_ups['default']} in other phases.\n"
    )

    lr = c.logistics_rules
    add("## 6. Logistics flags (not scored)\n")
    add(
        f"Role rules (demo): office {lr.office_area + ', ' if lr.office_area else ''}{lr.office_city}, {lr.work_mode}, "
        f"{lr.office_days_per_week} days a week; CTC up to {lr.ctc_lpa.max:g} LPA; notice up to "
        f"{lr.notice_period_max_days} days; joining within {lr.joining_within_days} days; experience "
        f"{lr.experience_months.min:g} to {lr.experience_months.max:g} months.\n"
    )
    add(
        "Each item is shown as **aligned / not aligned / conditional / not confirmed / N/A**. A missing answer is *not confirmed*, never *not aligned*.\n"
    )
    add("| ID | Item | Question | Record |\n|---|---|---|---|")
    for i in r.logistics:
        add(f"| {i.id} | {i.name} | {i.question} | {i.record} |")

    add("\n## 7. Personal and professional alignment (notes only, not scored)\n")
    add(f"Team's preferred lean for P07: **{c.preferred_lean}**.\n")
    add("| ID | Dimension | Question | Record |\n|---|---|---|---|")
    for i in r.qualitative:
        add(f"| {i.id} | {i.name} | {i.question} | {i.record} |")

    add("\n## 8. Resume verification (status shown to HR)\n")
    add("| ID | Area | Probe |\n|---|---|---|")
    for i in r.verification:
        add(f"| {i.id} | {i.name} | {i.probe} |")
    add(
        "\nStatuses: resume-reported, verbally confirmed, clarified, unresolved, independently verified, unavailable."
    )
    return "\n".join(out) + "\n"


def main() -> None:
    key = sys.argv[1] if len(sys.argv) > 1 else "ai_engineer"
    path = REPO_ROOT / "docs" / f"rubric_{key}.md"
    path.write_text(render(key), encoding="utf-8")
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
