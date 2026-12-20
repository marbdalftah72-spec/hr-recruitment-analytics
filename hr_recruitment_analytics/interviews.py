"""Interview scheduling and outcomes."""
from __future__ import annotations

from .errors import NotFoundError, StateError
from .models import Interview
from .scheduling import find_conflicts
from .validation import require_nonempty, validate_interview_type, validate_positive_int


class InterviewService:
    def __init__(self, store):
        self.store = store

    @property
    def _rows(self) -> dict:
        return self.store.collection("interviews")

    def schedule(self, application_id, interviewer, scheduled_at, **kwargs) -> dict:
        if application_id not in self.store.collection("applications"):
            raise NotFoundError(f"application not found: {application_id}")
        duration = validate_positive_int(kwargs.get("duration_minutes", 60), "duration_minutes")
        when = require_nonempty(scheduled_at, "scheduled_at")
        conflicts = find_conflicts(list(self._rows.values()), interviewer, when, duration)
        if conflicts and not kwargs.get("allow_conflict"):
            raise StateError(f"interviewer {interviewer!r} has a conflicting interview")
        row = Interview(
            application_id=application_id,
            interviewer=require_nonempty(interviewer, "interviewer"),
            scheduled_at=when,
            interview_type=validate_interview_type(kwargs.get("interview_type", "video")),
            duration_minutes=duration, location=kwargs.get("location", ""),
            notes=kwargs.get("notes", ""),
        )
        self._rows[row.id] = row.to_dict()
        return dict(self._rows[row.id])

    def get(self, interview_id: str) -> dict:
        try:
            return dict(self._rows[interview_id])
        except KeyError:
            raise NotFoundError(f"interview not found: {interview_id}")

    def _set_status(self, interview_id: str, status: str, notes: str = "") -> dict:
        row = self.get(interview_id)
        if row["status"] in {"completed", "cancelled"} and status != row["status"]:
            raise StateError(f"interview already {row['status']}")
        row["status"] = status
        if notes:
            row["notes"] = notes
        self._rows[interview_id] = row
        return dict(row)

    def complete(self, interview_id: str, notes: str = "") -> dict:
        return self._set_status(interview_id, "completed", notes)

    def cancel(self, interview_id: str, notes: str = "") -> dict:
        return self._set_status(interview_id, "cancelled", notes)

    def mark_no_show(self, interview_id: str) -> dict:
        return self._set_status(interview_id, "no_show")

    def list(self, application_id=None, interviewer=None, status=None) -> list[dict]:
        rows = list(self._rows.values())
        if application_id:
            rows = [r for r in rows if r["application_id"] == application_id]
        if interviewer:
            rows = [r for r in rows if r["interviewer"].lower() == interviewer.lower()]
        if status:
            rows = [r for r in rows if r["status"] == status]
        return sorted((dict(r) for r in rows), key=lambda r: r["scheduled_at"])

    def upcoming(self, after: str) -> list[dict]:
        return [r for r in self.list(status="scheduled") if r["scheduled_at"] >= after]
