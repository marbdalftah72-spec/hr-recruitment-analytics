import unittest

from hr_recruitment_analytics import RecruitmentAPI
from hr_recruitment_analytics.errors import DuplicateError, NotFoundError, StateError, ValidationError
from hr_recruitment_analytics.pipeline import can_transition, next_stage, reached_stage
from hr_recruitment_analytics.utils import days_between, median, percentile, slugify
from hr_recruitment_analytics.validation import validate_email, validate_salary_range, validate_score


class TestUtilsValidation(unittest.TestCase):
    def test_slugify(self):
        self.assertEqual(slugify("Backend Engineer!"), "backend-engineer")

    def test_days_between(self):
        self.assertEqual(days_between("2026-01-01", "2026-01-11"), 10)

    def test_median_and_percentile(self):
        self.assertEqual(median([1, 3, 5]), 3)
        self.assertEqual(percentile([], 90), 0.0)
        self.assertAlmostEqual(percentile([0, 10], 50), 5.0)

    def test_validate_email_ok(self):
        self.assertEqual(validate_email(" A@Example.COM "), "a@example.com")

    def test_validate_email_bad(self):
        with self.assertRaises(ValidationError):
            validate_email("not-an-email")

    def test_validate_score_bounds(self):
        self.assertEqual(validate_score(4), 4.0)
        with self.assertRaises(ValidationError):
            validate_score(6)

    def test_salary_range(self):
        self.assertEqual(validate_salary_range(10, 20), (10.0, 20.0))
        with self.assertRaises(ValidationError):
            validate_salary_range(30, 20)


class TestPipeline(unittest.TestCase):
    def test_next_stage(self):
        self.assertEqual(next_stage("applied"), "screening")
        self.assertIsNone(next_stage("hired"))
        self.assertIsNone(next_stage("rejected"))

    def test_transitions(self):
        self.assertTrue(can_transition("applied", "technical"))
        self.assertTrue(can_transition("technical", "rejected"))
        self.assertFalse(can_transition("hired", "rejected"))
        self.assertFalse(can_transition("applied", "applied"))
        self.assertFalse(can_transition("onsite", "applied"))

    def test_reached_stage(self):
        app = {"stage": "rejected", "history": [{"stage": "applied"}, {"stage": "technical"}]}
        self.assertTrue(reached_stage(app, "screening"))
        self.assertFalse(reached_stage(app, "offer"))


class TestJobsCandidates(unittest.TestCase):
    def setUp(self):
        self.api = RecruitmentAPI()

    def test_create_job_defaults(self):
        job = self.api.add_job("Backend Engineer", "Engineering")
        self.assertEqual(job["status"], "open")
        self.assertEqual(job["slug"], "backend-engineer")

    def test_create_job_invalid_salary(self):
        with self.assertRaises(ValidationError):
            self.api.add_job("X", "Y", salary_min=10, salary_max=5)

    def test_job_status_flow(self):
        job = self.api.add_job("Designer", "Design")
        self.assertEqual(self.api.jobs.update_status(job["id"], "paused")["status"], "paused")
        filled = self.api.jobs.update_status(job["id"], "filled")
        self.assertTrue(filled["closed_at"])
        with self.assertRaises(StateError):
            self.api.jobs.update_status(job["id"], "open")

    def test_job_not_found(self):
        with self.assertRaises(NotFoundError):
            self.api.jobs.get("job-missing")

    def test_candidate_duplicate_email(self):
        self.api.add_candidate("Maya Chen", "maya@example.com")
        with self.assertRaises(DuplicateError):
            self.api.add_candidate("Other", "MAYA@example.com")

    def test_candidate_skills_normalized(self):
        cand = self.api.add_candidate("A", "a@example.com", skills=["Python", "python", " SQL "])
        self.assertEqual(cand["skills"], ["python", "sql"])

    def test_candidate_filters(self):
        self.api.add_candidate("A", "a@example.com", skills=["python"], years_experience=5, source="referral")
        self.api.add_candidate("B", "b@example.com", skills=["figma"], years_experience=1)
        self.assertEqual(len(self.api.list_candidates(skill="python")), 1)
        self.assertEqual(len(self.api.list_candidates(min_experience=3)), 1)
        self.assertEqual(len(self.api.list_candidates(source="referral")), 1)

    def test_add_tags_and_skills(self):
        cand = self.api.add_candidate("A", "a@example.com")
        self.api.candidates.add_tags(cand["id"], ["Priority"])
        updated = self.api.candidates.add_skills(cand["id"], ["Go"])
        self.assertEqual(updated["skills"], ["go"])
        self.assertEqual(self.api.candidates.get(cand["id"])["tags"], ["priority"])


if __name__ == "__main__":
    unittest.main()
