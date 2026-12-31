"""nlqgate tests (ADR-0139)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "cohortgate"))

import nlqgate  # noqa: E402
import cohortgate  # noqa: E402

QUERY = ("patients with dementia aged 80 and over "
         "without delirium diagnosed this year")


class TestGlossary(unittest.TestCase):
    def test_glossary_is_closed_four_eyes(self):
        for key in nlqgate.GLOSSARY:
            entry = nlqgate.get_phrase(key)
            self.assertGreaterEqual(len(entry["ratified_by"]), 2)

    def test_unknown_phrase_refuses_naming_candidates(self):
        with self.assertRaises(nlqgate.NlqError) as ctx:
            nlqgate.get_phrase("vibes")
        self.assertIn("candidates", str(ctx.exception))

    def test_unratified_phrase_refuses(self):
        ghost = dict(nlqgate.GLOSSARY)
        ghost["vibe"] = {"contributes": {"kind": "inclusion",
                                         "params": {}},
                         "ratified_by": ("one",)}
        with self.assertRaises(nlqgate.NlqError):
            nlqgate.get_phrase("vibe", ghost)

    def test_bool_and_prose_refuse(self):
        with self.assertRaises(nlqgate.NlqError):
            nlqgate.get_phrase(True)
        with self.assertRaises(nlqgate.NlqError):
            nlqgate.parse_query("")


class TestParse(unittest.TestCase):
    def test_parse_is_deterministic(self):
        a = nlqgate.parse_query(QUERY)
        b = nlqgate.parse_query(QUERY.upper())
        self.assertEqual(a["ast_digest"], b["ast_digest"])
        self.assertEqual(a["status"], "DRAFT")
        self.assertEqual(a["commits"], 0)

    def test_uncovered_span_refuses_naming_it(self):
        with self.assertRaises(nlqgate.NlqError) as ctx:
            nlqgate.parse_query(QUERY + " and also something weird")
        self.assertIn("uncovered span", str(ctx.exception))
        self.assertIn("something weird", str(ctx.exception))

    def test_missing_anchor_refuses(self):
        with self.assertRaises(nlqgate.NlqError) as ctx:
            nlqgate.parse_query("patients with dementia")
        self.assertIn("index event", str(ctx.exception))

    def test_ast_shape(self):
        parsed = nlqgate.parse_query(QUERY)
        ast = parsed["ast"]
        self.assertEqual(ast["index_event"], "diagnosis")
        self.assertEqual(ast["window_days"], 0)
        kinds = [c["kind"] for c in ast["inclusions"]]
        self.assertEqual(kinds, ["inclusion", "inclusion"])
        self.assertEqual(len(ast["exclusions"]), 1)
        self.assertEqual(sorted(parsed["matched_phrases"]),
                         sorted(nlqgate.GLOSSARY))


class TestCompileThroughCohortgate(unittest.TestCase):
    def test_compiled_through_cohortgate(self):
        compiled = nlqgate.compile_query(QUERY)
        self.assertEqual(compiled["status"], "COMPILED")
        self.assertTrue(compiled["via"].startswith("cohortgate:"))
        self.assertEqual(compiled["compiled"]["status"], "COMPILED")

    def test_compiled_ast_runs_and_k_floor_rides(self):
        compiled = nlqgate.compile_query(QUERY)
        members = [{"id": "P-1", "birth_year": 1946,
                    "index_year": 2026,
                    "conditions": ["dementia"]}]
        run = cohortgate.run_cohort(compiled["compiled"], members)
        self.assertIn("k_floor_refusal", run)

    def test_replay_byte_identical(self):
        compiled = nlqgate.compile_query(QUERY)
        members = [
            {"id": "P-3", "birth_year": 1946, "index_year": 2026,
             "conditions": ["dementia"]},
            {"id": "P-1", "birth_year": 1946, "index_year": 2026,
             "conditions": ["dementia"]},
            {"id": "P-2", "birth_year": 1947, "index_year": 2026,
             "conditions": ["dementia"]},
            {"id": "P-4", "birth_year": None, "index_year": 2026,
             "conditions": ["dementia"]},
            {"id": "P-5", "birth_year": 1940, "index_year": 2026,
             "conditions": ["dementia", "delirium"]}]
        a = cohortgate.run_cohort(compiled["compiled"], members)
        b = cohortgate.run_cohort(compiled["compiled"],
                                  list(reversed(members)))
        self.assertEqual(a["membership_digest"],
                         b["membership_digest"])
        self.assertEqual(a["included"], ["P-1", "P-3"])
        self.assertEqual(a["excluded"], ["P-2", "P-5"])
        self.assertEqual(a["unknown_birth_dates"], ["P-4"])


class TestVerify(unittest.TestCase):
    def test_self_audit_refuses(self):
        parsed = nlqgate.parse_query(QUERY)
        with self.assertRaises(nlqgate.NlqError):
            nlqgate.verify_parse(parsed, reporter="a", auditor="a")

    def test_verify_ok(self):
        parsed = nlqgate.parse_query(QUERY)
        v = nlqgate.verify_parse(parsed, reporter="a", auditor="b")
        self.assertFalse(v["overridden"])


class TestPostureAndCensus(unittest.TestCase):
    def test_posture_all_false(self):
        self.assertFalse(any(nlqgate.POSTURE.values()))

    def test_census(self):
        c = nlqgate.census()
        self.assertEqual(c["package"], "nlqgate")
        self.assertEqual(c["version"], nlqgate.__version__)
        self.assertEqual(c["phrase_count"], 4)
        self.assertEqual(c["adopter_count"], 1)
        self.assertEqual(c["adopters"], ["packages/trialmatch"])
        self.assertFalse(any(c["posture"].values()))


if __name__ == "__main__":
    unittest.main()
