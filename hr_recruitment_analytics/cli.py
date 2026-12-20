"""Command-line interface.

Examples:
    python -m hr_recruitment_analytics --db data.json demo
    python -m hr_recruitment_analytics --db data.json report
    python -m hr_recruitment_analytics --db data.json funnel
    python -m hr_recruitment_analytics --db data.json add-job "Backend Engineer" Engineering
"""
from __future__ import annotations

import argparse
import json
import sys

from .api import RecruitmentAPI
from .errors import RecruitmentError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="hr-recruitment-analytics",
                                     description="HR recruitment pipeline and analytics")
    parser.add_argument("--db", default="recruitment.json", help="JSON data file")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("demo", help="seed deterministic demo data")
    sub.add_parser("report", help="print Markdown report")
    sub.add_parser("dashboard", help="print text dashboard")
    sub.add_parser("funnel", help="print funnel as JSON")
    sub.add_parser("summary", help="print full summary as JSON")
    sub.add_parser("sources", help="print source effectiveness as JSON")
    sub.add_parser("list-jobs", help="list jobs")
    sub.add_parser("list-candidates", help="list candidates")
    sub.add_parser("list-applications", help="list applications")
    sub.add_parser("outbox", help="list queued notifications")

    p = sub.add_parser("add-job", help="create a job")
    p.add_argument("title"); p.add_argument("department")
    p.add_argument("--location", default="Remote")
    p.add_argument("--requirements", default="", help="comma-separated skills")
    p.add_argument("--salary-min", type=float, default=0)
    p.add_argument("--salary-max", type=float, default=0)
    p.add_argument("--openings", type=int, default=1)

    p = sub.add_parser("add-candidate", help="create a candidate")
    p.add_argument("name"); p.add_argument("email")
    p.add_argument("--skills", default="", help="comma-separated skills")
    p.add_argument("--years", type=float, default=0)
    p.add_argument("--source", default="direct")
    p.add_argument("--location", default="")

    p = sub.add_parser("apply", help="create an application")
    p.add_argument("candidate_id"); p.add_argument("job_id")
    p.add_argument("--source", default="direct")

    p = sub.add_parser("move", help="move an application to a stage")
    p.add_argument("application_id"); p.add_argument("stage")
    p.add_argument("--note", default="")

    p = sub.add_parser("advance", help="advance an application one stage")
    p.add_argument("application_id")

    p = sub.add_parser("search-candidates", help="search candidates")
    p.add_argument("query")

    p = sub.add_parser("search-jobs", help="search jobs")
    p.add_argument("query")

    p = sub.add_parser("export", help="export data")
    p.add_argument("kind", choices=["json", "applications-csv", "candidates-csv"])

    p = sub.add_parser("stale", help="list stale applications")
    p.add_argument("--days", type=int, default=14)
    return parser


def _split(text: str) -> list[str]:
    return [part.strip() for part in text.split(",") if part.strip()]


def _print_json(payload) -> None:
    print(json.dumps(payload, indent=2, sort_keys=True))


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    api = RecruitmentAPI.open(args.db)
    try:
        if args.command == "demo":
            _print_json(api.seed_demo())
        elif args.command == "report":
            print(api.report_markdown())
        elif args.command == "dashboard":
            print(api.report_text())
        elif args.command == "funnel":
            _print_json(api.analytics.funnel())
        elif args.command == "summary":
            print(api.report_json())
        elif args.command == "sources":
            _print_json(api.analytics.source_effectiveness())
        elif args.command == "list-jobs":
            _print_json(api.list_jobs())
        elif args.command == "list-candidates":
            _print_json(api.list_candidates())
        elif args.command == "list-applications":
            _print_json(api.applications.list())
        elif args.command == "outbox":
            _print_json(api.outbox.list())
        elif args.command == "add-job":
            _print_json(api.add_job(args.title, args.department, location=args.location,
                                    requirements=_split(args.requirements),
                                    salary_min=args.salary_min, salary_max=args.salary_max,
                                    openings=args.openings))
        elif args.command == "add-candidate":
            _print_json(api.add_candidate(args.name, args.email, skills=_split(args.skills),
                                          years_experience=args.years, source=args.source,
                                          location=args.location))
        elif args.command == "apply":
            _print_json(api.apply(args.candidate_id, args.job_id, source=args.source))
        elif args.command == "move":
            _print_json(api.move_application(args.application_id, args.stage, note=args.note))
        elif args.command == "advance":
            _print_json(api.advance_application(args.application_id))
        elif args.command == "search-candidates":
            _print_json(api.search_candidates(args.query))
        elif args.command == "search-jobs":
            _print_json(api.search_jobs(args.query))
        elif args.command == "export":
            print({"json": api.export_json,
                   "applications-csv": api.export_applications_csv,
                   "candidates-csv": api.export_candidates_csv}[args.kind]())
        elif args.command == "stale":
            _print_json(api.analytics.stale_applications(days=args.days))
    except RecruitmentError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    api.save()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
