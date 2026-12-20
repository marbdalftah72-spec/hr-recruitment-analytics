"""Job requisition service."""
from __future__ import annotations

from .errors import NotFoundError, StateError
from .models import Job
from .utils import normalize_tags, now_iso
from .validation import (require_nonempty, validate_employment_type,
                         validate_job_status, validate_positive_int,
                         validate_salary_range)


class JobService:
    def __init__(self, store):
        self.store = store

    @property
    def _jobs(self) -> dict:
        return self.store.collection("jobs")

    def create(self, title, department, **kwargs) -> dict:
        low, high = validate_salary_range(kwargs.get("salary_min", 0), kwargs.get("salary_max", 0))
        job = Job(
            title=require_nonempty(title, "title"),
            department=require_nonempty(department, "department"),
            location=kwargs.get("location", "Remote"),
            employment_type=validate_employment_type(kwargs.get("employment_type", "full_time")),
            status=validate_job_status(kwargs.get("status", "open")),
            description=kwargs.get("description", ""),
            requirements=normalize_tags(kwargs.get("requirements", [])),
            salary_min=low, salary_max=high,
            currency=kwargs.get("currency", "USD"),
            openings=validate_positive_int(kwargs.get("openings", 1), "openings"),
            hiring_manager=kwargs.get("hiring_manager", ""),
        )
        self._jobs[job.id] = job.to_dict()
        return dict(self._jobs[job.id])

    def get(self, job_id: str) -> dict:
        try:
            return dict(self._jobs[job_id])
        except KeyError:
            raise NotFoundError(f"job not found: {job_id}")

    def list(self, status: str | None = None, department: str | None = None) -> list[dict]:
        rows = list(self._jobs.values())
        if status:
            rows = [r for r in rows if r["status"] == validate_job_status(status)]
        if department:
            rows = [r for r in rows if r["department"].lower() == department.lower()]
        return sorted((dict(r) for r in rows), key=lambda r: (r["department"], r["title"]))

    def update_status(self, job_id: str, status: str) -> dict:
        job = self.get(job_id)
        new_status = validate_job_status(status)
        if job["status"] == "filled" and new_status == "open":
            raise StateError("a filled job cannot be reopened; create a new requisition")
        job["status"] = new_status
        job["closed_at"] = now_iso() if new_status in {"closed", "filled"} else ""
        self._jobs[job_id] = job
        return dict(job)

    def delete(self, job_id: str) -> bool:
        self.get(job_id)
        if any(a["job_id"] == job_id for a in self.store.collection("applications").values()):
            raise StateError("cannot delete a job that has applications")
        del self._jobs[job_id]
        return True

    def openings_total(self) -> int:
        return sum(j["openings"] for j in self._jobs.values() if j["status"] == "open")
