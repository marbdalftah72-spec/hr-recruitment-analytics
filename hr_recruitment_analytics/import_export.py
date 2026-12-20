"""CSV/JSON import and export with per-row error reporting."""
from __future__ import annotations

import csv
import io
import json

from .errors import RecruitmentError, ValidationError


def export_json(store) -> str:
    return json.dumps(store.snapshot(), indent=2, sort_keys=True)


def import_json(store, text: str) -> dict:
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValidationError(f"invalid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ValidationError("import payload must be a JSON object")
    imported = {}
    for name in ["jobs", "candidates", "applications", "interviews", "scorecards", "offers"]:
        rows = data.get(name, {})
        if isinstance(rows, dict):
            store.collection(name).update(rows)
            imported[name] = len(rows)
    return imported


def import_candidates_csv(api, text: str) -> dict:
    reader = csv.DictReader(io.StringIO(text))
    created, errors = [], []
    for line_no, row in enumerate(reader, start=2):
        try:
            skills = [s.strip() for s in (row.get("skills") or "").split(";") if s.strip()]
            cand = api.add_candidate(
                row.get("name", ""), row.get("email", ""),
                location=row.get("location", ""), current_title=row.get("current_title", ""),
                years_experience=row.get("years_experience") or 0, skills=skills,
                source=(row.get("source") or "direct").strip() or "direct")
            created.append(cand["id"])
        except RecruitmentError as exc:
            errors.append({"line": line_no, "error": str(exc)})
    return {"created": created, "errors": errors}


def import_jobs_csv(api, text: str) -> dict:
    reader = csv.DictReader(io.StringIO(text))
    created, errors = [], []
    for line_no, row in enumerate(reader, start=2):
        try:
            requirements = [s.strip() for s in (row.get("requirements") or "").split(";") if s.strip()]
            job = api.add_job(row.get("title", ""), row.get("department", ""),
                              location=row.get("location") or "Remote",
                              requirements=requirements,
                              salary_min=row.get("salary_min") or 0,
                              salary_max=row.get("salary_max") or 0)
            created.append(job["id"])
        except RecruitmentError as exc:
            errors.append({"line": line_no, "error": str(exc)})
    return {"created": created, "errors": errors}
