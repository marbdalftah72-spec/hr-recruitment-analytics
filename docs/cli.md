# CLI reference

Global option: `--db PATH` (default `recruitment.json`). The file is created
on first save and rewritten after every successful command. Domain errors
print `error: ...` to stderr and exit with status 1.

| Command | Description |
| --- | --- |
| `demo` | Seed deterministic demo data (3 jobs, 6 candidates, 6 applications) |
| `report` | Markdown recruitment report |
| `dashboard` | Compact text dashboard |
| `funnel` / `summary` / `sources` | Analytics as JSON |
| `list-jobs` / `list-candidates` / `list-applications` | Records as JSON |
| `outbox` | Queued notification messages |
| `add-job TITLE DEPARTMENT [--location] [--requirements a,b] [--salary-min] [--salary-max] [--openings]` | Create a job |
| `add-candidate NAME EMAIL [--skills a,b] [--years] [--source] [--location]` | Create a candidate |
| `apply CANDIDATE_ID JOB_ID [--source]` | Create an application |
| `advance APPLICATION_ID` | Move one stage forward |
| `move APPLICATION_ID STAGE [--note]` | Move to a named stage |
| `search-candidates QUERY` / `search-jobs QUERY` | Token search |
| `export json\|applications-csv\|candidates-csv` | Export to stdout |
| `stale [--days N]` | Applications idle in stage for at least N days |
