"""API-like facade: one object wiring every subsystem together.

This mirrors a REST resource surface (jobs, candidates, applications,
interviews, scorecards, offers, analytics) without needing a web server,
so it can be embedded, scripted, or wrapped by any HTTP framework later.
"""
from __future__ import annotations

from pathlib import Path

from .analytics import Analytics
from .applications import ApplicationService
from .candidates import CandidateService
from .config import Settings
from .import_export import export_json, import_candidates_csv, import_jobs_csv, import_json
from .interviews import InterviewService
from .jobs import JobService
from .notifications import Outbox
from .reporting import applications_csv, candidates_csv, markdown_report, summary_json, text_dashboard
from .scoring import OfferService, ScoringService
from .search import best_matches, search_candidates, search_jobs, skill_match
from .storage import Store


class RecruitmentAPI:
    def __init__(self, store: Store | None = None, settings: Settings | None = None):
        self.store = store or Store()
        self.settings = (settings or Settings()).validate()
        self.jobs = JobService(self.store)
        self.candidates = CandidateService(self.store)
        self.applications = ApplicationService(self.store)
        self.interviews = InterviewService(self.store)
        self.scoring = ScoringService(self.store, self.settings.weights)
        self.offers = OfferService(self.store)
        self.analytics = Analytics(self.store)
        self.outbox = Outbox(self.store)

    # -- construction / persistence -------------------------------------
    @classmethod
    def open(cls, path: str | Path, **kwargs) -> "RecruitmentAPI":
        return cls(store=Store.load(path), **kwargs)

    def save(self, path: str | Path | None = None) -> str:
        return str(self.store.save(path))

    # -- jobs & candidates ----------------------------------------------
    def add_job(self, title, department, **kwargs) -> dict:
        return self.jobs.create(title, department, **kwargs)

    def add_candidate(self, name, email, **kwargs) -> dict:
        return self.candidates.create(name, email, **kwargs)

    def list_jobs(self, **filters) -> list[dict]:
        return self.jobs.list(**filters)

    def list_candidates(self, **filters) -> list[dict]:
        return self.candidates.list(**filters)

    # -- applications -----------------------------------------------------
    def apply(self, candidate_id, job_id, notify: bool = True, **kwargs) -> dict:
        app = self.applications.apply(candidate_id, job_id, **kwargs)
        if notify:
            cand = self.candidates.get(candidate_id)
            job = self.jobs.get(job_id)
            self.outbox.enqueue(cand["email"], "application_received",
                                {"name": cand["name"], "job": job["title"]})
        return app

    def move_application(self, application_id, stage, notify: bool = True, **kwargs) -> dict:
        app = self.applications.move(application_id, stage, **kwargs)
        if notify:
            cand = self.candidates.get(app["candidate_id"])
            job = self.jobs.get(app["job_id"])
            template = "rejection" if stage == "rejected" else "stage_changed"
            self.outbox.enqueue(cand["email"], template,
                                {"name": cand["name"], "job": job["title"], "stage": stage})
        return app

    def advance_application(self, application_id, **kwargs) -> dict:
        app = self.applications.advance(application_id, **kwargs)
        return app

    # -- interviews, scoring, offers --------------------------------------
    def schedule_interview(self, application_id, interviewer, scheduled_at, **kwargs) -> dict:
        interview = self.interviews.schedule(application_id, interviewer, scheduled_at, **kwargs)
        app = self.applications.get(application_id)
        cand = self.candidates.get(app["candidate_id"])
        job = self.jobs.get(app["job_id"])
        self.outbox.enqueue(cand["email"], "interview_scheduled",
                            {"name": cand["name"], "job": job["title"], "when": scheduled_at})
        return interview

    def add_scorecard(self, application_id, reviewer, **scores) -> dict:
        return self.scoring.add_scorecard(application_id, reviewer, **scores)

    def extend_offer(self, application_id, salary, **kwargs) -> dict:
        offer = self.offers.extend(application_id, salary, **kwargs)
        app = self.applications.get(application_id)
        cand = self.candidates.get(app["candidate_id"])
        job = self.jobs.get(app["job_id"])
        self.outbox.enqueue(cand["email"], "offer_extended",
                            {"name": cand["name"], "job": job["title"]})
        return offer

    # -- search & matching --------------------------------------------------
    def search_candidates(self, query: str) -> list[dict]:
        return search_candidates(self.candidates.list(), query)

    def search_jobs(self, query: str) -> list[dict]:
        return search_jobs(self.jobs.list(), query)

    def match(self, candidate_id: str, job_id: str) -> dict:
        return skill_match(self.candidates.get(candidate_id), self.jobs.get(job_id))

    def best_jobs_for(self, candidate_id: str, limit: int = 5) -> list[dict]:
        return best_matches(self.candidates.get(candidate_id), self.jobs.list(), limit)

    # -- analytics & reporting ----------------------------------------------
    def summary(self) -> dict:
        return self.analytics.summary()

    def report_markdown(self) -> str:
        return markdown_report(self.summary(), self.settings.organization)

    def report_text(self) -> str:
        return text_dashboard(self.summary())

    def report_json(self) -> str:
        return summary_json(self.summary())

    def export_applications_csv(self) -> str:
        return applications_csv(self.store)

    def export_candidates_csv(self) -> str:
        return candidates_csv(self.store)

    def export_json(self) -> str:
        return export_json(self.store)

    def import_json(self, text: str) -> dict:
        return import_json(self.store, text)

    def import_candidates_csv(self, text: str) -> dict:
        return import_candidates_csv(self, text)

    def import_jobs_csv(self, text: str) -> dict:
        return import_jobs_csv(self, text)

    # -- demo data ------------------------------------------------------------
    def seed_demo(self) -> dict:
        """Deterministic sample data for demos and smoke tests."""
        job1 = self.add_job("Backend Engineer", "Engineering", location="Remote",
                            requirements=["python", "sql", "api"], salary_min=90000,
                            salary_max=130000, openings=2, hiring_manager="Alex Rivera")
        job2 = self.add_job("Product Designer", "Design", location="Berlin",
                            requirements=["figma", "research"], salary_min=70000, salary_max=95000)
        job3 = self.add_job("Data Analyst", "Data", location="Remote",
                            requirements=["sql", "python", "statistics"],
                            salary_min=75000, salary_max=105000)
        people = [
            ("Maya Chen", "maya@example.com", ["python", "sql", "api"], 6, "referral"),
            ("Omar Haddad", "omar@example.com", ["python", "docker"], 4, "job_board"),
            ("Lena Fischer", "lena@example.com", ["figma", "research", "prototyping"], 5, "careers_page"),
            ("Diego Ramos", "diego@example.com", ["sql", "python", "statistics"], 3, "referral"),
            ("Priya Nair", "priya@example.com", ["python", "sql", "statistics"], 7, "agency"),
            ("Tom Becker", "tom@example.com", ["figma", "illustration"], 2, "event"),
        ]
        cands = [self.add_candidate(name, email, skills=skills, years_experience=years,
                                    source=source)
                 for name, email, skills, years, source in people]
        apps = []
        plan = [(0, job1, ["screening", "phone_screen", "technical", "onsite", "final", "offer", "hired"]),
                (1, job1, ["screening", "rejected"]),
                (2, job2, ["screening", "phone_screen", "onsite", "final"]),
                (3, job3, ["screening", "technical"]),
                (4, job3, ["screening", "phone_screen", "technical", "onsite", "offer", "hired"]),
                (5, job2, ["rejected"])]
        for idx, job, stages in plan:
            app = self.apply(cands[idx]["id"], job["id"], applied_at="2026-01-05",
                             source=people[idx][4])
            for step, stage in enumerate(stages):
                app = self.move_application(app["id"], stage, at=f"2026-01-{10 + step * 3:02d}")
            apps.append(app)
        self.schedule_interview(apps[2]["id"], "Alex Rivera", "2026-02-02T10:00:00",
                                interview_type="panel")
        self.add_scorecard(apps[0]["id"], "Alex Rivera", skills=5, experience=4,
                           communication=5, culture=4, recommendation="strong_yes")
        self.add_scorecard(apps[4]["id"], "Sam Ortiz", skills=4, experience=5,
                           communication=4, culture=5, recommendation="yes")
        offer = self.extend_offer(apps[0]["id"], 120000, extended_at="2026-01-28")
        self.offers.decide(offer["id"], True, decided_at="2026-01-30")
        return {"jobs": [job1["id"], job2["id"], job3["id"]],
                "candidates": [c["id"] for c in cands],
                "applications": [a["id"] for a in apps]}
