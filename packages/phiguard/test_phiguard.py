"""Tests for phiguard (ADR-0125)."""

import copy
import unittest

import phiguard

CLEAN = {"id": "doc-clean", "tokens": ["the", "patient", "recovered",
                                       "well"]}
LEAKY = {"id": "doc-leaky", "tokens": ["amina", "was", "seen",
                                       "2026-03-01", "at", "clinic"]}


class TestRegistry(unittest.TestCase):
    def test_closed_five(self):
        self.assertEqual(sorted(phiguard.IDENTIFIER_CLASSES),
                         ["contact-points", "dates-of-service",
                          "person-names", "record-numbers",
                          "small-geography"])

    def test_all_ratified(self):
        for entry in phiguard.IDENTIFIER_CLASSES.values():
            self.assertGreaterEqual(len(entry["ratified_by"]), 2)

    def test_unknown_refuses(self):
        with self.assertRaises(phiguard.GuardError):
            phiguard.get_class("ghost")

    def test_unratified_refuses(self):
        ghost = copy.deepcopy(phiguard.IDENTIFIER_CLASSES)
        ghost["ghost"] = {"name": "g", "seeded": ["x"], "floor": 0,
                          "ratified_by": ("one",)}
        with self.assertRaises(phiguard.GuardError):
            phiguard.get_class("ghost", ghost)


class TestFourEyes(unittest.TestCase):
    def test_propose_draft_never_applies(self):
        reg = copy.deepcopy(phiguard.IDENTIFIER_CLASSES)
        draft = phiguard.propose_class(
            "biometrics", {"name": "b", "seeded": ["fp-"],
                           "floor": 0},
            proposer="guard-sade", registry=reg)
        self.assertEqual(draft["status"], "DRAFT")
        self.assertNotIn("biometrics", reg)

    def test_duplicate_refuses(self):
        reg = copy.deepcopy(phiguard.IDENTIFIER_CLASSES)
        with self.assertRaises(phiguard.GuardError):
            phiguard.propose_class(
                "person-names", {"name": "x", "seeded": ["y"],
                                 "floor": 0},
                proposer="guard-sade", registry=reg)

    def test_bad_floor_refuses(self):
        with self.assertRaises(phiguard.GuardError):
            phiguard.propose_class("x", {"name": "x",
                                         "seeded": ["y"],
                                         "floor": True},
                                   proposer="guard-sade")

    def test_no_seed_list_refuses(self):
        with self.assertRaises(phiguard.GuardError):
            phiguard.propose_class("x", {"name": "x", "floor": 0},
                                   proposer="guard-sade")

    def test_self_ratify_refuses(self):
        draft = phiguard.propose_class(
            "x", {"name": "x", "seeded": ["y"], "floor": 0},
            proposer="guard-sade")
        with self.assertRaises(phiguard.GuardError):
            phiguard.ratify_class(draft, ratifier="guard-sade")

    def test_ratify_applies(self):
        reg = {}
        draft = phiguard.propose_class(
            "x", {"name": "x", "seeded": ["y"], "floor": 0},
            proposer="guard-sade", registry=reg)
        out = phiguard.ratify_class(draft, ratifier="guard-tunde",
                                    registry=reg)
        self.assertEqual(out["status"], "RATIFIED")
        self.assertEqual(len(reg["x"]["ratified_by"]), 2)


class TestScan(unittest.TestCase):
    def test_clean_no_hits(self):
        out = phiguard.scan_document(CLEAN)
        self.assertEqual(out["hit_count"], 0)

    def test_hits_named_with_spans(self):
        out = phiguard.scan_document(LEAKY)
        self.assertEqual(out["hit_count"], 2)
        spans = {(h["class"], h["index"]) for h in out["hits"]}
        self.assertIn(("person-names", 0), spans)
        self.assertIn(("dates-of-service", 3), spans)

    def test_bool_tokens_refuse(self):
        with self.assertRaises(phiguard.GuardError):
            phiguard.scan_document({"id": "x", "tokens": True})

    def test_missing_id_refuses(self):
        with self.assertRaises(phiguard.GuardError):
            phiguard.scan_document({"tokens": []})

    def test_nonstring_token_refuses(self):
        with self.assertRaises(phiguard.GuardError):
            phiguard.scan_document({"id": "x", "tokens": [1]})


class TestVerdict(unittest.TestCase):
    def test_clean_releases(self):
        out = phiguard.release_verdict(CLEAN)
        self.assertTrue(out["released"])
        self.assertEqual(out["breaches"], {})

    def test_leaky_refuses_naming_spans(self):
        out = phiguard.release_verdict(LEAKY)
        self.assertFalse(out["released"])
        self.assertEqual(out["breaches"]["person-names"], [0])
        self.assertEqual(out["breaches"]["dates-of-service"], [3])

    def test_floors_are_data(self):
        out = phiguard.release_verdict(CLEAN)
        self.assertTrue(all(f == 0 for f in out["floors"].values()))


class TestVerify(unittest.TestCase):
    def test_self_audit_refuses(self):
        with self.assertRaises(phiguard.GuardError):
            phiguard.verify_verdict(CLEAN, reporter="g-a",
                                    auditor="g-a")

    def test_overridden_never(self):
        out = phiguard.verify_verdict(LEAKY, reporter="g-a",
                                      auditor="g-b")
        self.assertIs(out["overridden"], False)
        self.assertFalse(out["released"])


class TestCensus(unittest.TestCase):
    def test_census_pins(self):
        c = phiguard.census()
        self.assertEqual(c["version"], "1.0.0")
        self.assertEqual(c["class_count"], 5)
        self.assertEqual(len(c["posture"]), 7)
        self.assertTrue(all(v is False for v in c["posture"].values()))
        self.assertEqual(c["adopters"], ["packages/docclean"])
        self.assertEqual(c["adopted_from_birth"], "wave 61 (ADR-0125)")


if __name__ == "__main__":
    unittest.main()
