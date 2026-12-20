# Architecture

## Layers

1. **Foundation** — `errors`, `utils`, `config`, `validation`. No state;
   every write path validates through `validation` before touching data.
2. **Records & persistence** — `models` defines dataclasses; `storage.Store`
   keeps plain JSON-serializable dicts and saves atomically (temp file +
   rename) so a crash never corrupts the data file.
3. **Domain services** — `jobs`, `candidates`, `applications`, `interviews`,
   `scoring` (scorecards + offers). Each service owns one collection and
   enforces its invariants: unique candidate emails, no duplicate active
   applications, no applications to closed jobs, no interviewer double
   booking, terminal pipeline stages are final.
4. **Insight** — `analytics` derives funnel/conversion/time-to-hire/source/
   department/offer/interview metrics from application history; `search`
   provides token search and skill matching; `reporting` renders Markdown,
   text, CSV, and JSON.
5. **Interfaces** — `api.RecruitmentAPI` is an API-like facade mirroring a
   REST resource surface; `cli` exposes the same operations as subcommands.
   Notifications are queued to an outbox (`notifications`) rather than sent,
   keeping the core deterministic and testable.

## Design choices

- **History-first analytics.** Applications record every stage change with a
  date, so funnel counts reflect stages *reached*, not just current stage.
- **Plain dicts at rest.** Services return copies of dicts, which makes
  JSON persistence, CSV export, and embedding trivial.
- **No dependencies.** Standard library only; the whole platform runs
  anywhere Python 3.10+ runs.
