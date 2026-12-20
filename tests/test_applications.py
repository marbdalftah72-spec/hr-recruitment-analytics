import unittest

from hr_recruitment_analytics import RecruitmentAPI
from hr_recruitment_analytics.errors import DuplicateError, NotFoundError, StateError


class TestApplications(unittest.TestCase):
    def setUp(self):
        self.api = RecruitmentAPI()
        self.job = self.api.add_job("Backend Engineer", "Engineering")
        self.cand = self.api.add_candidate("Maya Chen", "maya@example.com")

    def test_apply_creates_history_and_notification(self):
        app = self.api.apply(self.cand["id"], self.job["id"], applied_at="2026-01-05")
        self.assertEqual(app["stage"], "applied")
        self.assertEqual(len(app["history"]), 1)
        self.assertEqual(len(self.api.outbox.list()), 1)
        self.assertIn("Backend Engineer", self.api.outbox.list()[0]["body"])

    def test_apply_duplicate_active(self):
        self.api.apply(self.cand["id"], self.job["id"])
        with self.assertRaises(DuplicateError):
            self.api.apply(self.cand["id"], self.job["id"])

    def test_apply_closed_job(self):
        self.api.jobs.update_status(self.job["id"], "closed")
        with self.assertRaises(StateError):
            self.api.apply(self.cand["id"], self.job["id"])

    def test_apply_missing_records(self):
        with self.assertRaises(NotFoundError):
            self.api.apply("cand-x", self.job["id"])
        with self.assertRaises(NotFoundError):
            self.api.apply(self.cand["id"], "job-x")

    def test_advance_and_move(self):
        app = self.api.apply(self.cand["id"], self.job["id"])
        self.assertEqual(self.api.advance_application(app["id"])["stage"], "screening")
        moved = self.api.move_application(app["id"], "technical", note="strong screen")
        self.assertEqual(moved["history"][-1]["note"], "strong screen")

    def test_reject_is_terminal(self):
        app = self.api.apply(self.cand["id"], self.job["id"])
        self.api.applications.reject(app["id"])
        with self.assertRaises(StateError):
            self.api.advance_application(app["id"])

    def test_reapply_after_rejection_allowed(self):
        app = self.api.apply(self.cand["id"], self.job["id"])
        self.api.applications.reject(app["id"])
        again = self.api.apply(self.cand["id"], self.job["id"])
        self.assertNotEqual(app["id"], again["id"])

    def test_withdraw(self):
        app = self.api.apply(self.cand["id"], self.job["id"])
        self.assertEqual(self.api.applications.withdraw(app["id"])["stage"], "withdrawn")

    def test_notes(self):
        app = self.api.apply(self.cand["id"], self.job["id"])
        self.api.applications.add_note(app["id"], "Alex", "Great portfolio")
        notes = self.api.applications.notes_for(app["id"])
        self.assertEqual(len(notes), 1)
        self.assertEqual(notes[0]["author"], "Alex")

    def test_list_filters(self):
        app = self.api.apply(self.cand["id"], self.job["id"])
        self.assertEqual(len(self.api.applications.list(job_id=self.job["id"])), 1)
        self.assertEqual(len(self.api.applications.list(stage="applied")), 1)
        self.assertEqual(len(self.api.applications.list(stage="hired")), 0)
        self.assertEqual(app["candidate_id"], self.cand["id"])


class TestInterviewsScheduling(unittest.TestCase):
    def setUp(self):
        self.api = RecruitmentAPI()
        self.api.seed_demo()
        self.app_id = self.api.applications.list()[0]["id"]

    def test_schedule_and_complete(self):
        row = self.api.schedule_interview(self.app_id, "Sam Ortiz", "2026-03-01T09:00:00")
        self.assertEqual(row["status"], "scheduled")
        self.assertEqual(self.api.interviews.complete(row["id"])["status"], "completed")
        with self.assertRaises(StateError):
            self.api.interviews.cancel(row["id"])

    def test_conflict_detection(self):
        self.api.schedule_interview(self.app_id, "Sam Ortiz", "2026-03-01T09:00:00")
        with self.assertRaises(StateError):
            self.api.schedule_interview(self.app_id, "Sam Ortiz", "2026-03-01T09:30:00")
        ok = self.api.schedule_interview(self.app_id, "Sam Ortiz", "2026-03-01T10:00:00")
        self.assertEqual(ok["status"], "scheduled")

    def test_upcoming(self):
        self.api.schedule_interview(self.app_id, "Sam Ortiz", "2026-03-05T09:00:00")
        rows = self.api.interviews.upcoming("2026-03-01T00:00:00")
        self.assertTrue(all(r["scheduled_at"] >= "2026-03-01T00:00:00" for r in rows))
        self.assertGreaterEqual(len(rows), 1)

    def test_free_slots(self):
        from hr_recruitment_analytics.scheduling import free_slots, generate_slots
        self.assertEqual(len(generate_slots("2026-03-02")), 8)
        self.api.schedule_interview(self.app_id, "Sam Ortiz", "2026-03-02T09:00:00")
        slots = free_slots(self.api.interviews.list(), "Sam Ortiz", "2026-03-02")
        self.assertEqual(len(slots), 7)


if __name__ == "__main__":
    unittest.main()
