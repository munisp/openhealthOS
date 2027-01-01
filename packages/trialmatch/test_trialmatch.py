
import unittest
from trialmatch import TrialRegistry, match, screen, TrialError


def _reg():
    r = TrialRegistry()
    r.register("MAL-2026-01", protocol_version="3.1", site="LUTH",
               ratified_by="irb-chair",
               inclusion=[{"field": "age", "op": "gte", "value": 18},
                          {"field": "diagnosis", "op": "eq",
                           "value": "uncomplicated-malaria"},
                          {"field": "parasite_density", "op": "gte",
                           "value": 1000}],
               exclusion=[{"field": "pregnant", "op": "eq", "value": True},
                          {"field": "severe_comorbidity", "op": "eq",
                           "value": True}])
    return r


ELIGIBLE = {"age": 30, "diagnosis": "uncomplicated-malaria",
            "parasite_density": 5000, "pregnant": False,
            "severe_comorbidity": False}


class TestTrialMatch(unittest.TestCase):
    def test_eligible_patient(self):
        v, d = match(_reg().trial("MAL-2026-01"), ELIGIBLE)
        self.assertEqual(v, "eligible")
        self.assertTrue(all(i["result"] for i in d["inclusion"]))

    def test_exclusion_beats_inclusion(self):
        pheno = dict(ELIGIBLE, pregnant=True)
        v, d = match(_reg().trial("MAL-2026-01"), pheno)
        self.assertEqual(v, "excluded")
        self.assertIn("hit_exclusion", d)

    def test_missing_data_is_unknown_not_eligible(self):
        pheno = {"age": 30, "diagnosis": "uncomplicated-malaria",
                 "parasite_density": 5000}  # exclusion fields absent
        v, d = match(_reg().trial("MAL-2026-01"), pheno)
        self.assertEqual(v, "unknown")

    def test_failed_inclusion_excludes(self):
        v, d = match(_reg().trial("MAL-2026-01"), dict(ELIGIBLE, age=12))
        self.assertEqual(v, "excluded")

    def test_screen_orders_eligible_first(self):
        out = screen(_reg(), "MAL-2026-01", {
            "p1": dict(ELIGIBLE, pregnant=True),
            "p2": ELIGIBLE,
            "p3": {"age": 40},
        })
        self.assertEqual([o["verdict"] for o in out],
                         ["eligible", "unknown", "excluded"])

    def test_protocol_version_on_every_row(self):
        out = screen(_reg(), "MAL-2026-01", {"p1": ELIGIBLE})
        self.assertEqual(out[0]["protocol_version"], "3.1")

    def test_no_protocol_version_refused(self):
        r = TrialRegistry()
        with self.assertRaises(TrialError):
            r.register("X", protocol_version="", inclusion=[],
                       exclusion=[], site="s", ratified_by="y")

    def test_code_in_rules_refused(self):
        r = TrialRegistry()
        with self.assertRaises(TrialError):
            r.register("X", protocol_version="1", site="s",
                       ratified_by="y",
                       inclusion=[{"field": "age", "op": "eval",
                                   "value": "__import__('os')"}],
                       exclusion=[])

    def test_advisory_note_present(self):
        out = screen(_reg(), "MAL-2026-01", {"p1": ELIGIBLE})
        self.assertIn("consent", out[0]["note"])


if __name__ == "__main__":
    unittest.main()


class TestCohortReplayReport(unittest.TestCase):
    def test_engine_and_replay(self):
        import trialmatch  # noqa: E402
        rep = trialmatch.cohort_replay_report()
        self.assertTrue(rep["engine"].startswith(
            "cohortgate:cohortgate@"))
        self.assertTrue(rep["replay_identical"])

    def test_buckets(self):
        import trialmatch  # noqa: E402
        run = trialmatch.cohort_replay_report()["run"]
        self.assertEqual(run["included"], ["P-1", "P-3"])
        self.assertEqual(run["excluded"], ["P-2", "P-5"])
        self.assertEqual(run["unknown_birth_dates"], ["P-4"])

    def test_adopted_from_birth(self):
        import trialmatch  # noqa: E402
        self.assertIn("wave 69",
                      trialmatch.cohort_replay_report()[
                          "adopted_from_birth"])


class TestNlqCohortReport(unittest.TestCase):
    def test_engine_and_replay(self):
        import trialmatch  # noqa: E402
        rep = trialmatch.nlq_cohort_report()
        self.assertTrue(rep["engine"].startswith(
            "nlqgate:nlqgate@"))
        self.assertTrue(rep["via"].startswith("cohortgate:"))
        self.assertTrue(rep["replay_identical"])

    def test_buckets_and_refusal(self):
        import trialmatch  # noqa: E402
        rep = trialmatch.nlq_cohort_report()
        self.assertEqual(rep["run"]["included"], ["P-1", "P-3"])
        self.assertIn("uncovered span", rep["uncovered_span_refusal"])

    def test_adopted_from_birth(self):
        import trialmatch  # noqa: E402
        self.assertIn("wave 70",
                      trialmatch.nlq_cohort_report()[
                          "adopted_from_birth"])


class TestProtocolImportReport(unittest.TestCase):
    def test_engine_and_verdicts(self):
        import trialmatch  # noqa: E402
        rep = trialmatch.protocol_import_report()
        self.assertTrue(rep["engine"].startswith(
            "protogate:protogate@"))
        self.assertEqual([s["verdict"] for s in rep["screened"]],
                         ["eligible", "excluded"])

    def test_paraphrase_refuses(self):
        import trialmatch  # noqa: E402
        self.assertIn("paraphrase",
                      trialmatch.protocol_import_report()[
                          "paraphrase_refusal"])

    def test_adopted_from_birth(self):
        import trialmatch  # noqa: E402
        self.assertIn("wave 71",
                      trialmatch.protocol_import_report()[
                          "adopted_from_birth"])


class TestCohortLoadReport(unittest.TestCase):
    def test_report_through_loadgate(self):
        import trialmatch
        rep = trialmatch.cohort_load_report()
        self.assertTrue(rep["engine"].startswith("loadgate:"))
        self.assertEqual(rep["result"]["profile"],
                         "cohort-replay-100k")
        self.assertTrue(rep["result"]["within_profile"])
        self.assertEqual(len(rep["result"]["elapsed_ms"]), 3)

    def test_report_is_draft(self):
        import trialmatch
        rep = trialmatch.cohort_load_report()
        self.assertTrue(rep["draft"])
