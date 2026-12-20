import json
import tempfile
import unittest
from pathlib import Path

from hr_recruitment_analytics import RecruitmentAPI
from hr_recruitment_analytics.notifications import render_template
from hr_recruitment_analytics.storage import Store


class TestReporting(unittest.TestCase):
    def setUp(self):
        self.api = RecruitmentAPI(); self.api.seed_demo()

    def test_markdown_report(self):
        text = self.api.report_markdown()
        self.assertIn("# Recruitment Report", text)
        self.assertIn("| hired | 2 |", text)
        self.assertIn("## Sources", text)

    def test_text_dashboard(self):
        self.assertIn("Recruitment dashboard", self.api.report_text())

    def test_json_report_parses(self):
        data = json.loads(self.api.report_json())
        self.assertEqual(data["funnel"]["total"], 6)

    def test_applications_csv(self):
        text = self.api.export_applications_csv()
        lines = text.strip().splitlines()
        self.assertEqual(len(lines), 7)  # header + 6
        self.assertIn("maya@example.com", text)

    def test_candidates_csv(self):
        text = self.api.export_candidates_csv()
        self.assertIn("name,email", text.splitlines()[0].replace("candidate_id,", ""))


class TestImportExportPersistence(unittest.TestCase):
    def test_json_round_trip(self):
        api = RecruitmentAPI(); api.seed_demo()
        other = RecruitmentAPI(); imported = other.import_json(api.export_json())
        self.assertEqual(imported["candidates"], 6)
        self.assertEqual(other.summary()["funnel"]["hired"], 2)

    def test_import_candidates_csv_with_errors(self):
        api = RecruitmentAPI()
        text = ("name,email,skills,years_experience,source\n"
                "Ana Ruiz,ana@example.com,python;sql,4,referral\n"
                "Bad Row,not-an-email,python,2,direct\n")
        result = api.import_candidates_csv(text)
        self.assertEqual(len(result["created"]), 1)
        self.assertEqual(len(result["errors"]), 1)
        self.assertEqual(result["errors"][0]["line"], 3)

    def test_import_jobs_csv(self):
        api = RecruitmentAPI()
        result = api.import_jobs_csv(
            "title,department,location,requirements,salary_min,salary_max\n"
            "Analyst,Data,Remote,sql;python,70000,90000\n")
        self.assertEqual(len(result["created"]), 1)
        self.assertEqual(api.list_jobs()[0]["requirements"], ["sql", "python"])

    def test_store_save_and_load(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "data.json"
            api = RecruitmentAPI.open(path); api.seed_demo(); api.save()
            self.assertTrue(path.exists())
            reopened = RecruitmentAPI.open(path)
            self.assertEqual(len(reopened.list_candidates()), 6)

    def test_store_load_missing_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Store.load(Path(tmp) / "missing.json")
            self.assertEqual(store.counts()["jobs"], 0)


class TestSearchMatchingNotifications(unittest.TestCase):
    def setUp(self):
        self.api = RecruitmentAPI(); self.ids = self.api.seed_demo()

    def test_search_candidates_by_skill(self):
        rows = self.api.search_candidates("python")
        self.assertGreaterEqual(len(rows), 3)
        self.assertTrue(all(r["_score"] >= 1 for r in rows))

    def test_search_jobs(self):
        rows = self.api.search_jobs("designer figma")
        self.assertEqual(rows[0]["title"], "Product Designer")

    def test_skill_match_full(self):
        match = self.api.match(self.ids["candidates"][0], self.ids["jobs"][0])
        self.assertEqual(match["match_rate"], 1.0)
        self.assertEqual(match["missing"], [])

    def test_best_jobs_for(self):
        rows = self.api.best_jobs_for(self.ids["candidates"][0])
        self.assertEqual(rows[0]["title"], "Backend Engineer")

    def test_template_rendering(self):
        text = render_template("stage_changed", {"name": "Maya", "job": "Engineer", "stage": "final"})
        self.assertIn("Maya", text); self.assertIn("final", text)

    def test_outbox_flush(self):
        queued = len(self.api.outbox.list(status="queued"))
        self.assertGreater(queued, 0)
        self.assertEqual(self.api.outbox.flush(), queued)
        self.assertEqual(len(self.api.outbox.list(status="queued")), 0)


if __name__ == "__main__":
    unittest.main()
