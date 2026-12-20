# Data model

The JSON store holds six collections keyed by id, plus `notes`, `outbox`,
and `meta`.

## Job
`id, title, slug, department, location, employment_type, status, description,
requirements[], salary_min, salary_max, currency, openings, hiring_manager,
created_at, closed_at`

Statuses: `draft, open, paused, closed, filled`. Employment types:
`full_time, part_time, contract, internship`.

## Candidate
`id, name, email (unique), phone, location, current_title, years_experience,
skills[], source, tags[], resume_url, created_at`

Sources: `referral, job_board, careers_page, agency, event, direct, other`.

## Application
`id, candidate_id, job_id, stage, applied_at, source, cover_note,
history[{stage, at, note}], updated_at`

Stages: `applied, screening, phone_screen, technical, onsite, final, offer,
hired, rejected, withdrawn`. History is append-only and drives analytics.

## Interview
`id, application_id, interviewer, scheduled_at, interview_type,
duration_minutes, location, status (scheduled/completed/cancelled/no_show),
notes, created_at`

## Scorecard
`id, application_id, reviewer, skills, experience, communication, culture`
(each 0–5), `recommendation (strong_no/no/neutral/yes/strong_yes), comments,
created_at`. Default weights: skills .35, experience .25, communication .20,
culture .20.

## Offer
`id, application_id, salary, currency, start_date,
status (extended/accepted/declined/expired), extended_at, decided_at`
