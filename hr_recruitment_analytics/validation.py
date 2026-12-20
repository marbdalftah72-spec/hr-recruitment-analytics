"""Input validation. Every public write path funnels through here."""
from __future__ import annotations

import re
from datetime import date

from .config import ALL_STAGES, EMPLOYMENT_TYPES, INTERVIEW_TYPES, JOB_STATUSES, RECOMMENDATIONS, SOURCES
from .errors import ValidationError
from .utils import parse_date

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def require_nonempty(value, field: str) -> str:
    text = str(value or "").strip()
    if not text:
        raise ValidationError(f"{field} must not be empty")
    return text


def validate_email(value: str) -> str:
    email = require_nonempty(value, "email").lower()
    if not EMAIL_RE.match(email):
        raise ValidationError(f"invalid email: {value!r}")
    return email


def validate_choice(value: str, choices, field: str) -> str:
    clean = require_nonempty(value, field).lower()
    if clean not in choices:
        raise ValidationError(f"{field} must be one of {list(choices)}, got {clean!r}")
    return clean


def validate_stage(value: str) -> str:
    return validate_choice(value, ALL_STAGES, "stage")


def validate_source(value: str) -> str:
    return validate_choice(value, SOURCES, "source")


def validate_employment_type(value: str) -> str:
    return validate_choice(value, EMPLOYMENT_TYPES, "employment_type")


def validate_job_status(value: str) -> str:
    return validate_choice(value, JOB_STATUSES, "status")


def validate_interview_type(value: str) -> str:
    return validate_choice(value, INTERVIEW_TYPES, "interview_type")


def validate_recommendation(value: str) -> str:
    return validate_choice(value, RECOMMENDATIONS, "recommendation")


def validate_score(value, field: str = "score", maximum: float = 5.0) -> float:
    try:
        score = float(value)
    except (TypeError, ValueError):
        raise ValidationError(f"{field} must be a number")
    if not 0 <= score <= maximum:
        raise ValidationError(f"{field} must be between 0 and {maximum}, got {score}")
    return score


def validate_salary_range(low, high) -> tuple[float, float]:
    try:
        low_f, high_f = float(low or 0), float(high or 0)
    except (TypeError, ValueError):
        raise ValidationError("salary values must be numbers")
    if low_f < 0 or high_f < 0:
        raise ValidationError("salary values must not be negative")
    if high_f and low_f > high_f:
        raise ValidationError("salary_min must not exceed salary_max")
    return low_f, high_f


def validate_experience(value) -> float:
    try:
        years = float(value or 0)
    except (TypeError, ValueError):
        raise ValidationError("years_experience must be a number")
    if not 0 <= years <= 70:
        raise ValidationError("years_experience must be between 0 and 70")
    return years


def validate_date_str(value: str, field: str = "date") -> str:
    text = require_nonempty(value, field)
    try:
        parsed = parse_date(text)
    except ValueError:
        raise ValidationError(f"{field} must be YYYY-MM-DD, got {value!r}")
    return parsed.isoformat()


def validate_not_future(value: str, field: str = "date", today: date | None = None) -> str:
    clean = validate_date_str(value, field)
    if parse_date(clean) > (today or date.today()):
        raise ValidationError(f"{field} must not be in the future")
    return clean


def validate_positive_int(value, field: str) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise ValidationError(f"{field} must be an integer")
    if number < 1:
        raise ValidationError(f"{field} must be >= 1")
    return number
