import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from hr_recruitment_analytics.cli import main


def run_cli(db, *argv):
    buffer = io.StringIO()
    with redirect_stdout(buffer):
        code = main(["--db", str(db), *argv])
    return code, buffer.getvalue()


class TestCLI(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "data.json"

    def tearDown(self):
        self.tmp.cleanup()

    def test_demo_then_funnel(self):
        code, out = run_cli(self.db, "demo")
        self.assertEqual(code, 0)
        self.assertEqual(len(json.loads(out)["jobs"]), 3)
        code, out = run_cli(self.db, "funnel")
        self.assertEqual(json.loads(out)["hired"], 2)

    def test_report_and_dashboard(self):
        run_cli(self.db, "demo")
        _, report = run_cli(self.db, "report")
        self.assertIn("Recruitment Report", report)
        _, dash = run_cli(self.db, "dashboard")
        self.assertIn("dashboard", dash)

    def test_add_job_candidate_apply_move(self):
        _, out = run_cli(self.db, "add-job", "Backend Engineer", "Engineering",
                         "--requirements", "python,sql")
        job_id = json.loads(out)["id"]
        _, out = run_cli(self.db, "add-candidate", "Maya Chen", "maya@example.com",
                         "--skills", "python,sql", "--source", "referral")
        cand_id = json.loads(out)["id"]
        _, out = run_cli(self.db, "apply", cand_id, job_id)
        app_id = json.loads(out)["id"]
        _, out = run_cli(self.db, "advance", app_id)
        self.assertEqual(json.loads(out)["stage"], "screening")
        _, out = run_cli(self.db, "move", app_id, "technical")
        self.assertEqual(json.loads(out)["stage"], "technical")

    def test_search_and_export(self):
        run_cli(self.db, "demo")
        _, out = run_cli(self.db, "search-candidates", "python")
        self.assertGreaterEqual(len(json.loads(out)), 3)
        _, out = run_cli(self.db, "export", "applications-csv")
        self.assertIn("application_id", out.splitlines()[0])

    def test_error_returns_nonzero(self):
        code, _ = run_cli(self.db, "move", "app-missing", "final")
        self.assertEqual(code, 1)

    def test_list_commands(self):
        run_cli(self.db, "demo")
        for command, expected in [("list-jobs", 3), ("list-candidates", 6),
                                  ("list-applications", 6)]:
            _, out = run_cli(self.db, command)
            self.assertEqual(len(json.loads(out)), expected, command)


if __name__ == "__main__":
    unittest.main()
