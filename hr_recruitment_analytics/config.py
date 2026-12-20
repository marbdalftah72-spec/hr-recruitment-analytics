"""Configuration defaults and pipeline constants."""
from __future__ import annotations

from dataclasses import dataclass, field

STAGES = [
    "applied", "screening", "phone_screen", "technical",
    "onsite", "final", "offer", "hired",
]
TERMINAL_STAGES = {"hired", "rejected", "withdrawn"}
ALL_STAGES = STAGES + ["rejected", "withdrawn"]
SOURCES = ["referral", "job_board", "careers_page", "agency", "event", "direct", "other"]
EMPLOYMENT_TYPES = ["full_time", "part_time", "contract", "internship"]
JOB_STATUSES = ["draft", "open", "paused", "closed", "filled"]
INTERVIEW_TYPES = ["phone", "video", "onsite", "panel", "technical", "culture"]
RECOMMENDATIONS = ["strong_no", "no", "neutral", "yes", "strong_yes"]
DEFAULT_WEIGHTS = {"skills": 0.35, "experience": 0.25, "communication": 0.20, "culture": 0.20}


@dataclass
class Settings:
    organization: str = "Example Organization"
    default_currency: str = "USD"
    stale_application_days: int = 14
    interview_duration_minutes: int = 60
    score_scale_max: float = 5.0
    weights: dict = field(default_factory=lambda: dict(DEFAULT_WEIGHTS))

    def validate(self) -> "Settings":
        from .errors import ValidationError
        if not self.organization.strip():
            raise ValidationError("organization must not be empty")
        if self.stale_application_days < 1:
            raise ValidationError("stale_application_days must be >= 1")
        total = sum(self.weights.values())
        if abs(total - 1.0) > 1e-6:
            raise ValidationError(f"weights must sum to 1.0, got {total}")
        return self
