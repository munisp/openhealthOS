"""omopgate tests (ADR-0144)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

import omopgate  # noqa: E402

RECORDS = [
    {"domain": "condition", "source_code": "E11",
     "person_ref": "P-2", "date": "2026-01-01"},
    {"domain": "condition", "source_code": "I10",
     "person_ref": "P-1", "date": "2026-01-01"},
    {"domain": "drug", "source_code": "MET500",
     "person_ref": "P-2", "date": "2026-01-02"},
]
MAPPINGS = {"E11": 201826, "I10": 320128, "MET500": 1503297}


class TestDomains(unittest.TestCase):
    def test_closed_four_eyes(self):
        for d in omopgate.DOMAINS:
            self.assertGreaterEqual(
                len(omopgate.get_domain(d)["ratified_by"]), 2)

    def test_unknown_refuses(self):
        with self.assertRaises(omopgate.OmopError) as ctx:
            omopgate.get_domain("vibe")
        self.assertIn("candidates", str(ctx.exception))

    def test_unratified_refuses(self):
        ghost = {"vibe": {"table": "t", "ratified_by": ("one",)}}
        with self.assertRaises(omopgate.OmopError):
            omopgate.get_domain("vibe", ghost)


class TestProject(unittest.TestCase):
    def test_projection(self):
        p = omopgate.project(RECORDS, MAPPINGS)
        self.assertEqual(p["status"], "PROJECTED")
        self.assertEqual(p["counts"]["rows"], 3)
        self.assertEqual(p["vocabulary_version"],
                         omopgate.VOCABULARY_VERSION)

    def test_deterministic_reversed(self):
        a = omopgate.project(RECORDS, MAPPINGS)
        b = omopgate.project(list(reversed(RECORDS)), MAPPINGS)
        self.assertEqual(a["projection_digest"],
                         b["projection_digest"])
        self.assertEqual([r["person_ref"] for r in a["rows"]],
                         ["P-1", "P-2", "P-2"])

    def test_unmapped_refuses_named(self):
        with self.assertRaises(omopgate.OmopError) as ctx:
            omopgate.project(RECORDS, {"E11": 201826})
        self.assertIn("I10", str(ctx.exception))
        self.assertIn("MET500", str(ctx.exception))

    def test_bad_vocab_refuses(self):
        with self.assertRaises(omopgate.OmopError):
            omopgate.project(RECORDS, MAPPINGS,
                             vocabulary_version="latest")

    def test_empty_records_refuse(self):
        with self.assertRaises(omopgate.OmopError):
            omopgate.project([], MAPPINGS)

    def test_untyped_record_refuses(self):
        with self.assertRaises(omopgate.OmopError):
            omopgate.project([{"domain": "condition"}], MAPPINGS)


class TestCensus(unittest.TestCase):
    def test_posture_and_census(self):
        self.assertFalse(any(omopgate.POSTURE.values()))
        c = omopgate.census()
        self.assertEqual(c["package"], "omopgate")
        self.assertEqual(c["domain_count"], 6)
        self.assertEqual(c["adopter_count"], 1)


if __name__ == "__main__":
    unittest.main()


class TestHierarchyDepth(unittest.TestCase):
    """T19 depth (ADR-0152): computed ancestor closures and
    deterministic rollups — never inferred."""

    RECORDS = [
        {"domain": "condition", "source_code": "E11",
         "person_ref": "P-1", "date": "2026-01-01"},
        {"domain": "drug", "source_code": "MET500",
         "person_ref": "P-1", "date": "2026-01-02"}]
    MAPPINGS = {"E11": 201826, "MET500": 1503297}

    def test_ancestors_computed(self):
        a = omopgate.ancestors(201826)
        self.assertEqual(a["ancestors"], [201820])
        self.assertEqual(a["depth"], 1)
        root = omopgate.ancestors(201820)
        self.assertEqual(root["ancestors"], [])
        self.assertEqual(root["depth"], 0)

    def test_unknown_concept_refuses_named(self):
        with self.assertRaises(omopgate.OmopError) as ctx:
            omopgate.ancestors(999999)
        self.assertIn("999999", str(ctx.exception))

    def test_rollup_maps_to_ancestors(self):
        out = omopgate.rollup(self.RECORDS, self.MAPPINGS)
        self.assertEqual(out["status"], "ROLLED-UP")
        self.assertEqual(out["counts"]["rolled"], 2)
        targets = {r["rolled_from"]: r["concept_id"]
                   for r in out["rows"]}
        self.assertEqual(targets[201826], 201820)
        self.assertEqual(targets[1503297], 1502809)

    def test_rollup_deterministic_across_order(self):
        a = omopgate.rollup(self.RECORDS, self.MAPPINGS)
        b = omopgate.rollup(list(reversed(self.RECORDS)),
                            self.MAPPINGS)
        self.assertEqual(a["rollup_digest"], b["rollup_digest"])

    def test_census_counts_hierarchy(self):
        c = omopgate.census()
        self.assertEqual(c["hierarchy_concept_count"], 6)
        self.assertEqual(c["version"], "1.1.0")
