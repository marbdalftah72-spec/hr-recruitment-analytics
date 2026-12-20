"""Calendar conflict detection and slot generation."""
from __future__ import annotations

from datetime import datetime, timedelta


def _parse(value: str) -> datetime:
    text = str(value).replace("Z", "+00:00")
    parsed = datetime.fromisoformat(text)
    return parsed.replace(tzinfo=None)


def overlaps(start_a, minutes_a, start_b, minutes_b) -> bool:
    a0, b0 = _parse(start_a), _parse(start_b)
    a1, b1 = a0 + timedelta(minutes=minutes_a), b0 + timedelta(minutes=minutes_b)
    return a0 < b1 and b0 < a1


def find_conflicts(interviews, interviewer: str, scheduled_at: str, duration: int) -> list[dict]:
    out = []
    for row in interviews:
        if row.get("status") != "scheduled":
            continue
        if row.get("interviewer", "").lower() != interviewer.lower():
            continue
        if overlaps(scheduled_at, duration, row["scheduled_at"], row.get("duration_minutes", 60)):
            out.append(dict(row))
    return out


def generate_slots(day: str, start_hour: int = 9, end_hour: int = 17,
                   slot_minutes: int = 60) -> list[str]:
    base = _parse(f"{day}T{start_hour:02d}:00:00")
    end = _parse(f"{day}T{end_hour:02d}:00:00")
    slots, cursor = [], base
    while cursor + timedelta(minutes=slot_minutes) <= end:
        slots.append(cursor.isoformat())
        cursor += timedelta(minutes=slot_minutes)
    return slots


def free_slots(interviews, interviewer: str, day: str, **kwargs) -> list[str]:
    duration = kwargs.get("slot_minutes", 60)
    return [slot for slot in generate_slots(day, **kwargs)
            if not find_conflicts(interviews, interviewer, slot, duration)]
