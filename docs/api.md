# API reference

`RecruitmentAPI` is the entry point. Construct in memory with
`RecruitmentAPI()` or bound to a JSON file with `RecruitmentAPI.open(path)`;
call `api.save()` to persist.

## Jobs and candidates

- `add_job(title, department, location=, employment_type=, requirements=,
  salary_min=, salary_max=, openings=, hiring_manager=)` → job dict
- `list_jobs(status=None, department=None)`
- `jobs.update_status(job_id, status)` — draft/open/paused/closed/filled
- `add_candidate(name, email, skills=, years_experience=, source=, tags=, ...)`
  — email must be unique
- `list_candidates(source=None, skill=None, min_experience=None)`

## Applications

- `apply(candidate_id, job_id, applied_at=None, source="direct")`
- `advance_application(application_id)` — one stage forward
- `move_application(application_id, stage, note="", at=None)`
- `applications.reject(id)` / `applications.withdraw(id)`
- `applications.add_note(id, author, text)`, `applications.notes_for(id)`

## Interviews, scorecards, offers

- `schedule_interview(application_id, interviewer, scheduled_at,
  interview_type="video", duration_minutes=60)` — raises on interviewer conflict
- `interviews.complete(id)` / `cancel(id)` / `mark_no_show(id)` / `upcoming(after)`
- `add_scorecard(application_id, reviewer, skills=, experience=,
  communication=, culture=, recommendation=)` — scores are 0–5
- `scoring.summary_for(application_id)`, `scoring.rank_applications(job_id=None)`
- `extend_offer(application_id, salary, ...)`, `offers.decide(offer_id, accepted)`

## Search, analytics, reporting

- `search_candidates(query)`, `search_jobs(query)`, `match(candidate_id, job_id)`,
  `best_jobs_for(candidate_id)`
- `analytics.funnel(job_id=None, department=None)`, `conversion_rates()`,
  `time_to_hire()`, `source_effectiveness()`, `department_stats()`,
  `stale_applications(days=14)`, `offer_stats()`, `interview_stats()`, `summary()`
- `report_markdown()`, `report_text()`, `report_json()`,
  `export_applications_csv()`, `export_candidates_csv()`, `export_json()`
- `import_candidates_csv(text)`, `import_jobs_csv(text)`, `import_json(text)`
  — CSV imports return `{"created": [...], "errors": [{"line": n, "error": ...}]}`

## Errors

All domain failures raise subclasses of `RecruitmentError`:
`ValidationError`, `NotFoundError`, `DuplicateError`, `StateError`,
`StorageError`.
