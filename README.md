# HR Recruitment Analytics

A dependency-free recruitment platform in pure Python (standard
library only): job requisitions, a candidate pool, an application pipeline
with a guarded stage machine, interview scheduling with conflict detection,
weighted scorecards, offers, a notification outbox, search and skill
matching, CSV/JSON import-export, JSON persistence, and an analytics
suite — funnel, conversion rates, time-to-hire, source effectiveness,
department breakdowns, stale-application detection, and offer/interview
statistics. Use it as a library through the API-like facade, or from the
command line.

## Quick start

```bash
cd project34-hr-recruitment-analytics
python -m hr_recruitment_analytics --db data.json demo
python -m hr_recruitment_analytics --db data.json report
python -m hr_recruitment_analytics --db data.json dashboard
python -m hr_recruitment_analytics --db data.json funnel
```

No installation and no third-party packages are required; Python 3.10+ is
enough. Optionally `pip install -e .` exposes the `hr-recruitment-analytics`
console script.

## CLI tour

```bash
# Create records
python -m hr_recruitment_analytics --db data.json add-job "Backend Engineer" Engineering \
    --requirements python,sql,api --salary-min 90000 --salary-max 130000 --openings 2
python -m hr_recruitment_analytics --db data.json add-candidate "Maya Chen" maya@example.com \
    --skills python,sql --years 6 --source referral

# Run the pipeline (ids are printed by the commands above)
python -m hr_recruitment_analytics --db data.json apply <candidate_id> <job_id>
python -m hr_recruitment_analytics --db data.json advance <application_id>
python -m hr_recruitment_analytics --db data.json move <application_id> technical --note "strong screen"

# Analyse and export
python -m hr_recruitment_analytics --db data.json summary
python -m hr_recruitment_analytics --db data.json sources
python -m hr_recruitment_analytics --db data.json stale --days 14
python -m hr_recruitment_analytics --db data.json search-candidates python
python -m hr_recruitment_analytics --db data.json export applications-csv
```

## Library usage

```python
from hr_recruitment_analytics import RecruitmentAPI

api = RecruitmentAPI.open("data.json")          # or RecruitmentAPI() in memory
job = api.add_job("Backend Engineer", "Engineering", requirements=["python", "sql"])
cand = api.add_candidate("Maya Chen", "maya@example.com", skills=["python", "sql"],
                         years_experience=6, source="referral")
app = api.apply(cand["id"], job["id"])
api.advance_application(app["id"])              # applied -> screening
api.schedule_interview(app["id"], "Alex Rivera", "2026-02-02T10:00:00")
api.add_scorecard(app["id"], "Alex Rivera", skills=5, experience=4,
                  communication=5, culture=4, recommendation="strong_yes")
print(api.report_markdown())
api.save()
```

## Pipeline stages

`applied → screening → phone_screen → technical → onsite → final → offer → hired`,
with `rejected` and `withdrawn` reachable from any non-terminal stage.
Forward moves (including skips) and one-step backward corrections are
allowed; terminal stages are final. Every move is recorded in the
application history, which powers funnel and time-to-hire analytics even
for candidates who were later rejected.

## Architecture

| Module | Responsibility |
| --- | --- |
| `config` | Stages, sources, settings, scoring weights |
| `validation` | All input validation in one place |
| `models` | Dataclass records (Job, Candidate, Application, Interview, Scorecard, Offer) |
| `storage` | JSON persistence with atomic writes |
| `pipeline` | Stage machine and transition rules |
| `jobs` / `candidates` / `applications` | Core record services |
| `interviews` / `scheduling` | Scheduling, conflicts, free slots |
| `scoring` | Weighted scorecards, ranking, offers |
| `analytics` | Funnel, conversion, time-to-hire, sources, departments |
| `search` | Token search and skill matching |
| `notifications` | Templated notification outbox |
| `reporting` | Markdown / text / CSV / JSON reports |
| `import_export` | CSV and JSON import with per-row errors |
| `api` | API-like facade wiring every subsystem |
| `cli` | Argparse command-line interface |

See `docs/` for the architecture, API reference, CLI reference, and data
model. `examples/demo.py` runs the seeded demo end to end.

## Tests

```bash
python -m unittest discover -s tests -v
```

## Author

Ammar, AI Engineer.

## License

MIT — see [LICENSE](LICENSE).


---

## 🖼️ Project Snapshot

![HR Recruitment Analytics cover](https://capsule-render.vercel.app/api?type=waving&color=0:355c7d,50:6c5b7b,100:c06c84&height=160&section=header&text=HR%20Recruitment%20Analytics&fontSize=38&fontColor=ffffff&animation=fadeIn)

![HR Recruitment Analytics repository card](https://github-readme-stats.vercel.app/api/pin/?username=marbdalftah72-spec&repo=hr-recruitment-analytics&theme=tokyonight&hide_border=true)

[🌐 Portfolio](https://marbdalftah72-spec.github.io/portfolio/) · [🐙 GitHub Profile](https://github.com/marbdalftah72-spec)
