"""archegate tests (ADR-0143)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

import archegate  # noqa: E402

BP = {"systolic": 120, "diastolic": 80, "position": "sitting"}


class TestArchetypes(unittest.TestCase):
    def test_closed_four_eyes(self):
        for a in archegate.ARCHETYPES:
            self.assertGreaterEqual(
                len(archegate.get_archetype(a)["ratified_by"]), 2)

    def test_unknown_refuses(self):
        with self.assertRaises(archegate.ArcheError) as ctx:
            archegate.get_archetype("vibe")
        self.assertIn("candidates", str(ctx.exception))

    def test_unratified_refuses(self):
        ghost = {"vibe": {"name": "v", "slots": {},
                          "ratified_by": ("one",)}}
        with self.assertRaises(archegate.ArcheError):
            archegate.get_archetype("vibe", ghost)


class TestValidate(unittest.TestCase):
    def test_valid(self):
        v = archegate.validate_record("observation-bp", BP)
        self.assertEqual(v["status"], "VALID")

    def test_unknown_slot_refuses_named(self):
        with self.assertRaises(archegate.ArcheError) as ctx:
            archegate.validate_record(
                "observation-bp", dict(BP, vibes=1))
        self.assertIn("vibes", str(ctx.exception))

    def test_missing_required_refuses_named(self):
        with self.assertRaises(archegate.ArcheError) as ctx:
            archegate.validate_record("observation-bp",
                                      {"systolic": 120})
        self.assertIn("diastolic", str(ctx.exception))

    def test_empty_refuses(self):
        with self.assertRaises(archegate.ArcheError):
            archegate.validate_record("observation-bp", {})


class TestFlatten(unittest.TestCase):
    def test_deterministic_digest(self):
        a = archegate.flatten("observation-bp", BP)
        shuffled = {"position": "sitting", "diastolic": 80,
                    "systolic": 120}
        b = archegate.flatten("observation-bp", shuffled)
        self.assertEqual(a["digest"], b["digest"])
        self.assertEqual(list(a["flat"]),
                         ["diastolic", "position", "systolic"])

    def test_optional_slot_absent_ok(self):
        f = archegate.flatten("observation-bp",
                              {"systolic": 120, "diastolic": 80})
        self.assertEqual(f["status"], "FLATTENED")


class TestCensus(unittest.TestCase):
    def test_posture_and_census(self):
        self.assertFalse(any(archegate.POSTURE.values()))
        c = archegate.census()
        self.assertEqual(c["package"], "archegate")
        self.assertEqual(c["archetype_count"], 2)
        self.assertEqual(c["adopter_count"], 1)


if __name__ == "__main__":
    unittest.main()
