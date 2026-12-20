"""Small pure helpers shared across subsystems."""
from __future__ import annotations

import re
import statistics
import uuid
from datetime import date, datetime, timezone


def new_id(prefix: str = "") -> str:
    raw = uuid.uuid4().hex[:12]
    return f"{prefix}-{raw}" if prefix else raw


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def today_iso() -> str:
    return date.today().isoformat()


def parse_date(value: str) -> date:
    """Parse YYYY-MM-DD or an ISO datetime into a date."""
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    text = str(value).strip()
    if "T" in text:
        text = text.split("T", 1)[0]
    return date.fromisoformat(text)


def days_between(start: str, end: str) -> int:
    return (parse_date(end) - parse_date(start)).days


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")
    return slug or "item"


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def safe_div(numerator: float, denominator: float, default: float = 0.0) -> float:
    return numerator / denominator if denominator else default


def mean(values) -> float:
    vals = list(values)
    return statistics.fmean(vals) if vals else 0.0


def median(values) -> float:
    vals = list(values)
    return float(statistics.median(vals)) if vals else 0.0


def percentile(values, pct: float) -> float:
    vals = sorted(values)
    if not vals:
        return 0.0
    if len(vals) == 1:
        return float(vals[0])
    rank = clamp(pct, 0, 100) / 100 * (len(vals) - 1)
    low = int(rank)
    high = min(low + 1, len(vals) - 1)
    frac = rank - low
    return vals[low] * (1 - frac) + vals[high] * frac


def normalize_tags(tags) -> list[str]:
    seen, out = set(), []
    for tag in tags or []:
        clean = str(tag).strip().lower()
        if clean and clean not in seen:
            seen.add(clean)
            out.append(clean)
    return out


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", str(text).lower())
