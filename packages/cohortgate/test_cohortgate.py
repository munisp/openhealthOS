"""Tests for cohortgate — a cohort you cannot replay is an anecdote."""

import unittest

import cohortgate


def _definition(**kw):
    base = {"name": "dementia-80plus",
            "concept_set_version": 3,
            "inclusions": [
                {"kind": "inclusion",
                 "params": {"has_condition": "dementia"}},
                {"kind": "inclusion", "params": {"min_age": 80}}],
            "exclusions": [
                {"kind": "exclusion",
                 "params": {"has_condition": "delirium"}}],
            "index_event": "diagnosis",
            "window_days": 0}
    base.update(kw)
    return base


def _members():
    return [{"id": "P-3", "birth_year": 1946, "index_year": 2026,
             "conditions": ["dementia"]},
            {"id": "P-1", "birth_year": 1946, "index_year": 2026,
             "conditions": ["dementia"]},
            {"id": "P-2", "birth_year": 1947, "index_year": 2026,
             "conditions": ["dementia"]},
            {"id": "P-4", "birth_year": None, "index_year": 2026,
             "conditions": ["dementia"]},
            {"id": "P-5", "birth_year": 1940, "index_year": 2026,
             "conditions": ["dementia", "delirium"]}]


class TestRegistry(unittest.TestCase):
    def test_four_closed_clauses(self):
        self.assertEqual(len(cohortgate.CLAUSES), 4)

    def test_every_clause_four_eyes(self):
        for entry in cohortgate.CLAUSES.values():
            self.assertGreaterEqual(len(entry["ratified_by"]), 2)

    def test_unknown_clause_refuses_naming_candidates(self):
        with self.assertRaises(cohortgate.CohortError) as ctx:
            cohortgate.get_clause("vibe")
        self.assertIn("inclusion", str(ctx.exception))


class TestCompile(unittest.TestCase):
    def test_compiled(self):
        self.assertEqual(cohortgate.compile_definition(
            _definition())["status"], "COMPILED")

    def test_missing_field_refuses_naming_it(self):
        d = _definition()
        del d["index_event"]
        with self.assertRaises(cohortgate.CohortError) as ctx:
            cohortgate.compile_definition(d)
        self.assertIn("index_event", str(ctx.exception))

    def test_concept_set_version_is_positive_int(self):
        with self.assertRaises(cohortgate.CohortError):
            cohortgate.compile_definition(
                _definition(concept_set_version="v3"))
        with self.assertRaises(cohortgate.CohortError):
            cohortgate.compile_definition(
                _definition(concept_set_version=True))

    def test_untyped_clause_refuses(self):
        d = _definition(inclusions=["dementia"])
        with self.assertRaises(cohortgate.CohortError):
            cohortgate.compile_definition(d)


class TestRun(unittest.TestCase):
    def test_age_boundary_exact(self):
        run = cohortgate.run_cohort(_definition(), _members())
        self.assertEqual(run["included"], ["P-1", "P-3"])
        self.assertEqual(run["excluded"], ["P-2", "P-5"])
        self.assertEqual(run["unknown_birth_dates"], ["P-4"])

    def test_replay_is_byte_identical(self):
        a = cohortgate.run_cohort(_definition(), _members())
        b = cohortgate.run_cohort(_definition(),
                                  list(reversed(_members())))
        self.assertEqual(a["membership_digest"],
                         b["membership_digest"])
        self.assertEqual(a["included"], b["included"])

    def test_changed_concept_set_is_new_version(self):
        run = cohortgate.run_cohort(
            _definition(concept_set_version=4), _members())
        self.assertEqual(run["concept_set_version"], 4)

    def test_k_floor_refusal_stated(self):
        run = cohortgate.run_cohort(
            _definition(), [m for m in _members()
                            if m["id"] == "P-1"])
        self.assertIn("k_floor_refusal", run)
        self.assertIn("below k-floor", run["k_floor_refusal"])

    def test_empty_members_refuse(self):
        with self.assertRaises(cohortgate.CohortError):
            cohortgate.run_cohort(_definition(), [])


class TestVerify(unittest.TestCase):
    def test_verify(self):
        run = cohortgate.run_cohort(_definition(), _members())
        v = cohortgate.verify_run(run, reporter="a", auditor="b")
        self.assertEqual(v["counts"]["included"], 2)
        self.assertFalse(v["overridden"])

    def test_self_audit_refuses(self):
        run = cohortgate.run_cohort(_definition(), _members())
        with self.assertRaises(cohortgate.CohortError):
            cohortgate.verify_run(run, reporter="a", auditor="a")


class TestPostureCensus(unittest.TestCase):
    def test_posture_seven_false(self):
        self.assertEqual(len(cohortgate.POSTURE), 7)
        self.assertFalse(any(cohortgate.POSTURE.values()))

    def test_census(self):
        c = cohortgate.census()
        self.assertEqual(c["clause_count"], 4)
        self.assertEqual(c["k_floor"], 5)
        self.assertEqual(c["adopters"], ["packages/trialmatch"])


if __name__ == "__main__":
    unittest.main()
