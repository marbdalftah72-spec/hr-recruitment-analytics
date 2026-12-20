"""Human-readable reporting: Markdown, plain text, CSV rows."""
from __future__ import annotations

import csv
import io
import json

from .config import STAGES


def funnel_table(funnel: dict) -> str:
    lines = ["| Stage | Count |", "| --- | ---: |"]
    for stage in STAGES + ["rejected", "withdrawn", "total"]:
        lines.append(f"| {stage} | {funnel.get(stage, 0)} |")
    return "\n".join(lines)


def markdown_report(summary: dict, organization: str = "Organization") -> str:
    tth = summary["time_to_hire"]
    offers = summary["offers"]
    parts = [
        f"# Recruitment Report — {organization}", "",
        "## Pipeline funnel", "", funnel_table(summary["funnel"]), "",
        "## Conversion rates", "",
    ]
    for key, value in summary["conversion_rates"].items():
        parts.append(f"- {key}: {value:.1%}")
    parts += ["", "## Time to hire", "",
              f"- Hires: {tth['count']}",
              f"- Mean days: {tth['mean_days']}",
              f"- Median days: {tth['median_days']}",
              f"- P90 days: {tth['p90_days']}", "",
              "## Sources", "", "| Source | Applications | Hired | Hire rate |",
              "| --- | ---: | ---: | ---: |"]
    for row in summary["sources"]:
        parts.append(f"| {row['source']} | {row['applications']} | {row['hired']} | {row['hire_rate']:.1%} |")
    parts += ["", "## Departments", "", "| Department | Applications | Active | Hired |",
              "| --- | ---: | ---: | ---: |"]
    for row in summary["departments"]:
        parts.append(f"| {row['department']} | {row['applications']} | {row['active']} | {row['hired']} |")
    parts += ["", "## Offers", "",
              f"- Extended: {offers['extended']}",
              f"- Accepted: {offers['accepted']}",
              f"- Acceptance rate: {offers['acceptance_rate']:.1%}",
              f"- Mean accepted salary: {offers['mean_accepted_salary']}", ""]
    return "\n".join(parts)


def text_dashboard(summary: dict) -> str:
    counts = summary["counts"]
    lines = ["Recruitment dashboard", "=" * 24]
    for key, value in counts.items():
        lines.append(f"{key:>14}: {value}")
    lines.append(f"{'hire rate':>14}: {summary['conversion_rates'].get('applied->hired', 0):.1%}")
    lines.append(f"{'mean TTH':>14}: {summary['time_to_hire']['mean_days']} days")
    return "\n".join(lines)


def applications_csv(store) -> str:
    jobs = store.collection("jobs")
    candidates = store.collection("candidates")
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["application_id", "candidate", "email", "job", "department",
                     "stage", "source", "applied_at"])
    for app in sorted(store.collection("applications").values(), key=lambda a: a["applied_at"]):
        cand = candidates.get(app["candidate_id"], {})
        job = jobs.get(app["job_id"], {})
        writer.writerow([app["id"], cand.get("name", ""), cand.get("email", ""),
                         job.get("title", ""), job.get("department", ""),
                         app["stage"], app.get("source", ""), app["applied_at"]])
    return buffer.getvalue()


def candidates_csv(store) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["candidate_id", "name", "email", "location", "current_title",
                     "years_experience", "skills", "source"])
    for cand in sorted(store.collection("candidates").values(), key=lambda c: c["name"].lower()):
        writer.writerow([cand["id"], cand["name"], cand["email"], cand.get("location", ""),
                         cand.get("current_title", ""), cand.get("years_experience", 0),
                         ";".join(cand.get("skills", [])), cand.get("source", "")])
    return buffer.getvalue()


def summary_json(summary: dict) -> str:
    return json.dumps(summary, indent=2, sort_keys=True)
