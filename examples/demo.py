"""End-to-end demo: seed data, then print the report and rankings.

Run from the project root:  python examples/demo.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hr_recruitment_analytics import RecruitmentAPI  # noqa: E402


def main() -> None:
    api = RecruitmentAPI()
    api.seed_demo()
    print(api.report_text())
    print()
    print(api.report_markdown())
    print("Top ranked applications:")
    for row in api.scoring.rank_applications()[:3]:
        cand = api.candidates.get(row["candidate_id"])
        print(f"  {cand['name']}: weighted={row['weighted']} verdict={row['verdict']}")


if __name__ == "__main__":
    main()
