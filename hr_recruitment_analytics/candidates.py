"""Candidate pool service."""
from __future__ import annotations

from .errors import DuplicateError, NotFoundError
from .models import Candidate
from .utils import normalize_tags
from .validation import require_nonempty, validate_email, validate_experience, validate_source


class CandidateService:
    def __init__(self, store):
        self.store = store

    @property
    def _rows(self) -> dict:
        return self.store.collection("candidates")

    def create(self, name, email, **kwargs) -> dict:
        clean_email = validate_email(email)
        if any(c["email"] == clean_email for c in self._rows.values()):
            raise DuplicateError(f"candidate with email {clean_email} already exists")
        cand = Candidate(
            name=require_nonempty(name, "name"), email=clean_email,
            phone=kwargs.get("phone", ""), location=kwargs.get("location", ""),
            current_title=kwargs.get("current_title", ""),
            years_experience=validate_experience(kwargs.get("years_experience", 0)),
            skills=kwargs.get("skills", []),
            source=validate_source(kwargs.get("source", "direct")),
            tags=kwargs.get("tags", []), resume_url=kwargs.get("resume_url", ""),
        )
        self._rows[cand.id] = cand.to_dict()
        return dict(self._rows[cand.id])

    def get(self, candidate_id: str) -> dict:
        try:
            return dict(self._rows[candidate_id])
        except KeyError:
            raise NotFoundError(f"candidate not found: {candidate_id}")

    def find_by_email(self, email: str) -> dict | None:
        clean = validate_email(email)
        for row in self._rows.values():
            if row["email"] == clean:
                return dict(row)
        return None

    def list(self, source: str | None = None, skill: str | None = None,
             min_experience: float | None = None) -> list[dict]:
        rows = list(self._rows.values())
        if source:
            rows = [r for r in rows if r["source"] == validate_source(source)]
        if skill:
            rows = [r for r in rows if skill.lower() in r.get("skills", [])]
        if min_experience is not None:
            rows = [r for r in rows if r["years_experience"] >= min_experience]
        return sorted((dict(r) for r in rows), key=lambda r: r["name"].lower())

    def add_tags(self, candidate_id: str, tags) -> dict:
        row = self.get(candidate_id)
        row["tags"] = normalize_tags(list(row.get("tags", [])) + list(tags))
        self._rows[candidate_id] = row
        return dict(row)

    def add_skills(self, candidate_id: str, skills) -> dict:
        row = self.get(candidate_id)
        row["skills"] = normalize_tags(list(row.get("skills", [])) + list(skills))
        self._rows[candidate_id] = row
        return dict(row)

    def delete(self, candidate_id: str) -> bool:
        self.get(candidate_id)
        del self._rows[candidate_id]
        return True
