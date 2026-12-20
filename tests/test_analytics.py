import unittest

from hr_recruitment_analytics import RecruitmentAPI
from hr_recruitment_analytics.scoring import aggregate_scorecards, weighted_score


class TestScoring(unittest.TestCase):
    def test_weighted_score(self):
        card = {"skills": 5, "experience": 4, "communication": 5, "culture": 4}
        self.assertAlmostEqual(weighted_score(card), 5 * .35 + 4 * .25 + 5 * .20 + 4 * .20)

    def test_aggregate_empty(self):
        self.assertEqual(aggregate_scorecards([])["verdict"], "no_data")

    def test_aggregate_verdict_advance(self):
        cards = [{"skills": 5, "experience": 5, "communication": 4, "culture": 4,
                  "recommendation": "strong_yes"}]
        result = aggregate_scorecards(cards)
        self.assertEqual(result["verdict"], "advance")
        self.assertEqual(result["count"], 1)

    def test_scorecard_and_ranking(self):
        api = RecruitmentAPI(); api.seed_demo()
        ranked = api.scoring.rank_applications()
        self.assertEqual(len(ranked), 6)
        self.assertGreaterEqual(ranked[0]["weighted"], ranked[-1]["weighted"])
        self.assertGreater(ranked[0]["weighted"], 0)

    def test_offer_lifecycle(self):
        api = RecruitmentAPI(); ids = api.seed_demo()
        stats = api.analytics.offer_stats()
        self.assertEqual(stats["accepted"], 1)
        self.assertEqual(stats["acceptance_rate"], 1.0)
        offer = api.extend_offer(ids["applications"][2], 80000)
        decided = api.offers.decide(offer["id"], False)
        self.assertEqual(decided["status"], "declined")


class TestAnalyticsDemo(unittest.TestCase):
    def setUp(self):
        self.api = RecruitmentAPI()
        self.ids = self.api.seed_demo()

    def test_funnel_counts(self):
        funnel = self.api.analytics.funnel()
        self.assertEqual(funnel["total"], 6)
        self.assertEqual(funnel["applied"], 6)
        self.assertEqual(funnel["screening"], 5)
        self.assertEqual(funnel["hired"], 2)
        self.assertEqual(funnel["rejected"], 2)

    def test_conversion_rates(self):
        rates = self.api.analytics.conversion_rates()
        self.assertAlmostEqual(rates["applied->hired"], round(2 / 6, 4))
        self.assertIn("screening->phone_screen", rates)

    def test_time_to_hire(self):
        tth = self.api.analytics.time_to_hire()
        self.assertEqual(tth["count"], 2)
        self.assertGreater(tth["mean_days"], 0)
        self.assertGreaterEqual(tth["max_days"], tth["min_days"])

    def test_source_effectiveness(self):
        rows = self.api.analytics.source_effectiveness()
        referral = next(r for r in rows if r["source"] == "referral")
        self.assertEqual(referral["applications"], 2)
        self.assertEqual(referral["hired"], 1)

    def test_department_stats(self):
        rows = {r["department"]: r for r in self.api.analytics.department_stats()}
        self.assertEqual(rows["Engineering"]["applications"], 2)
        self.assertEqual(rows["Data"]["hired"], 1)

    def test_stale_applications(self):
        stale = self.api.analytics.stale_applications(days=14, today="2026-03-01")
        self.assertTrue(all(r["days_in_stage"] >= 14 for r in stale))
        self.assertTrue(all(r["stage"] not in {"hired", "rejected"} for r in stale))

    def test_interview_stats(self):
        stats = self.api.analytics.interview_stats()
        self.assertGreaterEqual(stats["total"], 1)

    def test_summary_shape(self):
        summary = self.api.summary()
        for key in ["counts", "funnel", "conversion_rates", "time_to_hire",
                    "sources", "departments", "offers", "interviews"]:
            self.assertIn(key, summary)

    def test_funnel_by_job(self):
        funnel = self.api.analytics.funnel(job_id=self.ids["jobs"][0])
        self.assertEqual(funnel["total"], 2)
        self.assertEqual(funnel["hired"], 1)


if __name__ == "__main__":
    unittest.main()
