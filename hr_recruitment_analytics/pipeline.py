"""Hiring pipeline stage machine."""
from __future__ import annotations

from .config import ALL_STAGES, STAGES, TERMINAL_STAGES
from .errors import StateError
from .validation import validate_stage


def stage_index(stage: str) -> int:
    stage = validate_stage(stage)
    return STAGES.index(stage) if stage in STAGES else -1


def is_terminal(stage: str) -> bool:
    return validate_stage(stage) in TERMINAL_STAGES


def next_stage(stage: str) -> str | None:
    stage = validate_stage(stage)
    if stage not in STAGES:
        return None
    idx = STAGES.index(stage)
    return STAGES[idx + 1] if idx + 1 < len(STAGES) else None


def can_transition(current: str, target: str) -> bool:
    current, target = validate_stage(current), validate_stage(target)
    if current == target:
        return False
    if current in TERMINAL_STAGES:
        return False
    if target in {"rejected", "withdrawn"}:
        return True
    # Forward moves (including skips) and one-step backward corrections.
    return stage_index(target) >= stage_index(current) - 1


def assert_transition(current: str, target: str) -> None:
    if not can_transition(current, target):
        raise StateError(f"cannot move application from {current!r} to {target!r}")


def reached_stage(application: dict, stage: str) -> bool:
    """True if the application ever reached at least ``stage``."""
    target = stage_index(stage)
    if application.get("stage") == "hired":
        return True
    best = -1
    for event in application.get("history", []):
        best = max(best, stage_index(event.get("stage", "applied")))
    best = max(best, stage_index(application.get("stage", "applied")))
    return best >= target


def all_stage_names() -> list[str]:
    return list(ALL_STAGES)
