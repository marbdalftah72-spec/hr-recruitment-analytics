"""Application lifecycle: apply, advance, reject, withdraw, notes."""
from __future__ import annotations

from .errors import DuplicateError, NotFoundError, StateError
from .models import Application
from .pipeline import assert_transition, is_terminal, next_stage
from .utils import new_id, now_iso, today_iso
from .validation import validate_date_str, validate_source, validate_stage


class ApplicationService:
    def __init__(self, store):
        self.store = store

    @property
    def _rows(self) -> dict:
        return self.store.collection("applications")

    def apply(self, candidate_id: str, job_id: str, **kwargs) -> dict:
        if candidate_id not in self.store.collection("candidates"):
            raise NotFoundError(f"candidate not found: {candidate_id}")
        job = self.store.collection("jobs").get(job_id)
        if job is None:
            raise NotFoundError(f"job not found: {job_id}")
        if job["status"] != "open":
            raise StateError(f"job {job_id} is not open (status={job['status']})")
        for row in self._rows.values():
            if row["candidate_id"] == candidate_id and row["job_id"] == job_id \
                    and not is_terminal(row["stage"]):
                raise DuplicateError("candidate already has an active application for this job")
        applied_at = validate_date_str(kwargs.get("applied_at") or today_iso(), "applied_at")
        app = Application(
            candidate_id=candidate_id, job_id=job_id,
            stage=validate_stage(kwargs.get("stage", "applied")),
            applied_at=applied_at,
            source=validate_source(kwargs.get("source", "direct")),
            cover_note=kwargs.get("cover_note", ""),
        )
        self._rows[app.id] = app.to_dict()
        return dict(self._rows[app.id])

    def get(self, application_id: str) -> dict:
        try:
            return dict(self._rows[application_id])
        except KeyError:
            raise NotFoundError(f"application not found: {application_id}")

    def list(self, job_id=None, candidate_id=None, stage=None) -> list[dict]:
        rows = list(self._rows.values())
        if job_id:
            rows = [r for r in rows if r["job_id"] == job_id]
        if candidate_id:
            rows = [r for r in rows if r["candidate_id"] == candidate_id]
        if stage:
            rows = [r for r in rows if r["stage"] == validate_stage(stage)]
        return sorted((dict(r) for r in rows), key=lambda r: r["applied_at"])

    def move(self, application_id: str, target_stage: str, note: str = "",
             at: str | None = None) -> dict:
        row = self.get(application_id)
        target = validate_stage(target_stage)
        assert_transition(row["stage"], target)
        when = validate_date_str(at or today_iso(), "at")
        row["stage"] = target
        row["updated_at"] = now_iso()
        row.setdefault("history", []).append({"stage": target, "at": when, "note": note})
        self._rows[application_id] = row
        return dict(row)

    def advance(self, application_id: str, note: str = "", at: str | None = None) -> dict:
        row = self.get(application_id)
        nxt = next_stage(row["stage"])
        if nxt is None:
            raise StateError(f"application in stage {row['stage']!r} cannot advance")
        return self.move(application_id, nxt, note=note, at=at)

    def reject(self, application_id: str, note: str = "", at: str | None = None) -> dict:
        return self.move(application_id, "rejected", note=note, at=at)

    def withdraw(self, application_id: str, note: str = "", at: str | None = None) -> dict:
        return self.move(application_id, "withdrawn", note=note, at=at)

    def add_note(self, application_id: str, author: str, text: str) -> dict:
        self.get(application_id)
        if not text.strip():
            raise StateError("note text must not be empty")
        note = {"id": new_id("note"), "application_id": application_id,
                "author": author, "text": text.strip(), "created_at": now_iso()}
        self.store.data["notes"].append(note)
        return dict(note)

    def notes_for(self, application_id: str) -> list[dict]:
        return [dict(n) for n in self.store.data["notes"]
                if n["application_id"] == application_id]
