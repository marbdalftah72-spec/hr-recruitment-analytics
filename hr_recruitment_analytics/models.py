"""Dataclass records. Plain dicts at rest, typed objects in code."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field

from .utils import new_id, normalize_tags, now_iso, slugify


@dataclass
class Job:
    title: str
    department: str
    location: str = "Remote"
    employment_type: str = "full_time"
    status: str = "open"
    description: str = ""
    requirements: list = field(default_factory=list)
    salary_min: float = 0.0
    salary_max: float = 0.0
    currency: str = "USD"
    openings: int = 1
    hiring_manager: str = ""
    id: str = field(default_factory=lambda: new_id("job"))
    created_at: str = field(default_factory=now_iso)
    closed_at: str = ""

    @property
    def slug(self) -> str:
        return slugify(self.title)

    def to_dict(self) -> dict:
        data = asdict(self)
        data["slug"] = self.slug
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "Job":
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


@dataclass
class Candidate:
    name: str
    email: str
    phone: str = ""
    location: str = ""
    current_title: str = ""
    years_experience: float = 0.0
    skills: list = field(default_factory=list)
    source: str = "direct"
    tags: list = field(default_factory=list)
    resume_url: str = ""
    id: str = field(default_factory=lambda: new_id("cand"))
    created_at: str = field(default_factory=now_iso)

    def __post_init__(self):
        self.skills = normalize_tags(self.skills)
        self.tags = normalize_tags(self.tags)
        self.email = self.email.strip().lower()

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Candidate":
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


@dataclass
class Application:
    candidate_id: str
    job_id: str
    stage: str = "applied"
    applied_at: str = field(default_factory=lambda: now_iso()[:10])
    source: str = "direct"
    cover_note: str = ""
    history: list = field(default_factory=list)
    id: str = field(default_factory=lambda: new_id("app"))
    updated_at: str = field(default_factory=now_iso)

    def __post_init__(self):
        if not self.history:
            self.history = [{"stage": self.stage, "at": self.applied_at, "note": "created"}]

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Application":
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


@dataclass
class Interview:
    application_id: str
    interviewer: str
    scheduled_at: str
    interview_type: str = "video"
    duration_minutes: int = 60
    location: str = ""
    status: str = "scheduled"  # scheduled | completed | cancelled | no_show
    notes: str = ""
    id: str = field(default_factory=lambda: new_id("int"))
    created_at: str = field(default_factory=now_iso)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Interview":
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


@dataclass
class Scorecard:
    application_id: str
    reviewer: str
    skills: float = 0.0
    experience: float = 0.0
    communication: float = 0.0
    culture: float = 0.0
    recommendation: str = "neutral"
    comments: str = ""
    id: str = field(default_factory=lambda: new_id("score"))
    created_at: str = field(default_factory=now_iso)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Scorecard":
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


@dataclass
class Offer:
    application_id: str
    salary: float
    currency: str = "USD"
    start_date: str = ""
    status: str = "extended"  # extended | accepted | declined | expired
    extended_at: str = field(default_factory=lambda: now_iso()[:10])
    decided_at: str = ""
    id: str = field(default_factory=lambda: new_id("offer"))

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Offer":
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})
