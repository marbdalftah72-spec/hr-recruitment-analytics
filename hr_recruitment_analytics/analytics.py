"""Recruitment analytics: funnel, conversion, time-to-hire, sources."""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date

from .config import STAGES
from .pipeline import is_terminal, reached_stage
from .utils import days_between, mean, median, parse_date, percentile, safe_div


class Analytics:
    def __init__(self, store):
        self.store = store

    @property
    def _apps(self) -> list[dict]:
        return list(self.store.collection("applications").values())

    def _filtered(self, job_id=None, department=None) -> list[dict]:
        apps = self._apps
        if job_id:
            apps = [a for a in apps if a["job_id"] == job_id]
        if department:
            jobs = self.store.collection("jobs")
            apps = [a for a in apps
                    if jobs.get(a["job_id"], {}).get("department", "").lower() == department.lower()]
        return apps

    def funnel(self, job_id=None, department=None) -> dict:
        apps = self._filtered(job_id, department)
        counts = {stage: sum(1 for a in apps if reached_stage(a, stage)) for stage in STAGES}
        counts["rejected"] = sum(1 for a in apps if a["stage"] == "rejected")
        counts["withdrawn"] = sum(1 for a in apps if a["stage"] == "withdrawn")
        counts["total"] = len(apps)
        return counts

    def conversion_rates(self, job_id=None) -> dict:
        funnel = self.funnel(job_id=job_id)
        rates = {}
        for prev, nxt in zip(STAGES, STAGES[1:]):
            rates[f"{prev}->{nxt}"] = round(safe_div(funnel[nxt], funnel[prev]), 4)
        rates["applied->hired"] = round(safe_div(funnel["hired"], funnel["applied"]), 4)
        return rates

    def current_stage_counts(self) -> dict:
        return dict(Counter(a["stage"] for a in self._apps))

    def time_to_hire(self, job_id=None) -> dict:
        durations = []
        for app in self._filtered(job_id):
            if app["stage"] != "hired":
                continue
            hired_at = next((e["at"] for e in reversed(app.get("history", []))
                             if e["stage"] == "hired"), app["applied_at"])
            durations.append(days_between(app["applied_at"], hired_at))
        return {"count": len(durations), "mean_days": round(mean(durations), 2),
                "median_days": round(median(durations), 2),
                "p90_days": round(percentile(durations, 90), 2),
                "min_days": min(durations) if durations else 0,
                "max_days": max(durations) if durations else 0}

    def source_effectiveness(self) -> list[dict]:
        grouped: dict[str, list[dict]] = defaultdict(list)
        for app in self._apps:
            grouped[app.get("source", "direct")].append(app)
        rows = []
        for source, apps in grouped.items():
            hired = sum(1 for a in apps if a["stage"] == "hired")
            interviewed = sum(1 for a in apps if reached_stage(a, "technical"))
            rows.append({"source": source, "applications": len(apps), "interviewed": interviewed,
                         "hired": hired, "hire_rate": round(safe_div(hired, len(apps)), 4),
                         "interview_rate": round(safe_div(interviewed, len(apps)), 4)})
        return sorted(rows, key=lambda r: (-r["hire_rate"], -r["applications"]))

    def department_stats(self) -> list[dict]:
        jobs = self.store.collection("jobs")
        grouped: dict[str, list[dict]] = defaultdict(list)
        for app in self._apps:
            grouped[jobs.get(app["job_id"], {}).get("department", "Unknown")].append(app)
        return [{"department": dept, "applications": len(apps),
                 "hired": sum(1 for a in apps if a["stage"] == "hired"),
                 "active": sum(1 for a in apps if not is_terminal(a["stage"]))}
                for dept, apps in sorted(grouped.items())]

    def stale_applications(self, days: int = 14, today: str | None = None) -> list[dict]:
        reference = parse_date(today) if today else date.today()
        stale = []
        for app in self._apps:
            if is_terminal(app["stage"]):
                continue
            last = app.get("history", [{}])[-1].get("at", app["applied_at"])
            age = (reference - parse_date(last)).days
            if age >= days:
                stale.append({**app, "days_in_stage": age})
        return sorted(stale, key=lambda r: -r["days_in_stage"])

    def offer_stats(self) -> dict:
        offers = list(self.store.collection("offers").values())
        accepted = sum(1 for o in offers if o["status"] == "accepted")
        declined = sum(1 for o in offers if o["status"] == "declined")
        decided = accepted + declined
        salaries = [o["salary"] for o in offers if o["status"] == "accepted"]
        return {"extended": len(offers), "accepted": accepted, "declined": declined,
                "acceptance_rate": round(safe_div(accepted, decided), 4),
                "mean_accepted_salary": round(mean(salaries), 2)}

    def interview_stats(self) -> dict:
        rows = list(self.store.collection("interviews").values())
        by_status = Counter(r["status"] for r in rows)
        completed = by_status.get("completed", 0)
        return {"total": len(rows), "by_status": dict(by_status),
                "completion_rate": round(safe_div(completed, len(rows)), 4),
                "no_show_rate": round(safe_div(by_status.get("no_show", 0), len(rows)), 4)}

    def summary(self) -> dict:
        return {"counts": self.store.counts(), "funnel": self.funnel(),
                "conversion_rates": self.conversion_rates(),
                "time_to_hire": self.time_to_hire(),
                "sources": self.source_effectiveness(),
                "departments": self.department_stats(),
                "offers": self.offer_stats(), "interviews": self.interview_stats(),
                "current_stages": self.current_stage_counts()}
