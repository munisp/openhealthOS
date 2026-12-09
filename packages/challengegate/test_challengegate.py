"""Tests for challengegate — the adversarial-stability rail."""

import unittest

import challengegate
from challengegate import (
    ChallengeRefusal, assert_challenged, assert_stability_floor,
    census, stability_report,
)


def _draft(**over):
    base = {
        "id": "demo-draft-1",
        "text": "Draft impression for clinician review.",
        "variants": [
            {"perturbation": "entity-removal", "changed": False},
            {"perturbation": "confounder-injection", "changed": False},
            {"perturbation": "severity-flip", "changed": False},
        ],
    }
    base.update(over)
    return base


class TestAssertChallenged(unittest.TestCase):
    def test_good_draft_passes(self):
        out = assert_challenged(_draft())
        self.assertTrue(out["challenged"])
        self.assertEqual(out["variant_count"], 3)

    def test_non_dict_refuses(self):
        with self.assertRaises(ChallengeRefusal) as cm:
            assert_challenged("a draft is not prose")
        self.assertIn("refused", str(cm.exception))

    def test_empty_text_refuses(self):
        with self.assertRaises(ChallengeRefusal) as cm:
            assert_challenged(_draft(text=""))
        self.assertIn("absence is not a value", str(cm.exception))

    def test_missing_variants_refuses(self):
        d = _draft()
        del d["variants"]
        with self.assertRaises(ChallengeRefusal) as cm:
            assert_challenged(d)
        self.assertIn("unchallenged draft", str(cm.exception))
        self.assertIn("ADR-0112", str(cm.exception))

    def test_empty_variants_refuses(self):
        with self.assertRaises(ChallengeRefusal) as cm:
            assert_challenged(_draft(variants=[]))
        self.assertIn("unchallenged draft", str(cm.exception))

    def test_non_list_variants_refuses(self):
        with self.assertRaises(ChallengeRefusal) as cm:
            assert_challenged(_draft(variants={"perturbation": "x"}))
        self.assertIn("variant list is data", str(cm.exception))

    def test_non_dict_variant_refuses(self):
        with self.assertRaises(ChallengeRefusal) as cm:
            assert_challenged(_draft(variants=["entity-removal"]))
        self.assertIn("variants are data", str(cm.exception))

    def test_unknown_perturbation_refuses_naming_candidates(self):
        with self.assertRaises(ChallengeRefusal) as cm:
            assert_challenged(_draft(variants=[
                {"perturbation": "style-drift", "changed": False}]))
        self.assertIn("style-drift", str(cm.exception))
        for cand in challengegate.PERTURBATIONS:
            self.assertIn(cand, str(cm.exception))

    def test_missing_changed_refuses(self):
        with self.assertRaises(ChallengeRefusal) as cm:
            assert_challenged(_draft(variants=[
                {"perturbation": "entity-removal"}]))
        self.assertIn("changed", str(cm.exception))

    def test_non_bool_changed_refuses(self):
        with self.assertRaises(ChallengeRefusal) as cm:
            assert_challenged(_draft(variants=[
                {"perturbation": "entity-removal", "changed": "yes"}]))
        self.assertIn("boolean", str(cm.exception))


class TestStabilityFloor(unittest.TestCase):
    def test_floor_accepts_pinned_value(self):
        self.assertEqual(
            assert_stability_floor(challengegate.STABILITY_FLOOR),
            challengegate.STABILITY_FLOOR)

    def test_bool_floor_refuses(self):
        with self.assertRaises(ChallengeRefusal) as cm:
            assert_stability_floor(True)
        self.assertIn("never a boolean", str(cm.exception))

    def test_prose_floor_refuses(self):
        with self.assertRaises(ChallengeRefusal):
            assert_stability_floor("half")

    def test_zero_floor_refuses(self):
        with self.assertRaises(ChallengeRefusal) as cm:
            assert_stability_floor(0.0)
        self.assertIn("never bites", str(cm.exception))

    def test_one_floor_refuses(self):
        with self.assertRaises(ChallengeRefusal) as cm:
            assert_stability_floor(1.0)
        self.assertIn("never passes", str(cm.exception))


class TestStabilityReport(unittest.TestCase):
    def test_stable_draft_auto_approves(self):
        report = stability_report([_draft()])
        self.assertEqual(report["draft_count"], 1)
        self.assertEqual(report["auto_approved"], 1)
        self.assertEqual(report["escalated"], 0)
        self.assertEqual(report["escalation_rate"], 0.0)
        self.assertEqual(report["floor"], challengegate.STABILITY_FLOOR)

    def test_below_floor_escalates_naming_attack(self):
        d = _draft(id="fragile-1", variants=[
            {"perturbation": "entity-removal", "changed": True},
            {"perturbation": "confounder-injection", "changed": True},
            {"perturbation": "severity-flip", "changed": False}])
        report = stability_report([d])
        self.assertEqual(report["escalated"], 1)
        entry = report["drafts_checked"][0]
        self.assertTrue(entry["escalated"])
        self.assertIn("entity-removal", entry["broken_by"])
        self.assertIn("confounder-injection", entry["broken_by"])
        self.assertNotIn("severity-flip", entry["broken_by"])

    def test_exact_floor_approves(self):
        # stability == floor is NOT below the floor
        d = _draft(variants=[
            {"perturbation": "entity-removal", "changed": False},
            {"perturbation": "severity-flip", "changed": True}])
        report = stability_report([d])
        self.assertEqual(report["escalated"], 0)

    def test_escalation_rate_computed(self):
        good = _draft(id="g")
        bad = _draft(id="b", variants=[
            {"perturbation": "entity-removal", "changed": True},
            {"perturbation": "confounder-injection", "changed": True},
            {"perturbation": "severity-flip", "changed": False}])
        report = stability_report([good, bad])
        self.assertEqual(report["escalation_rate"], 0.5)
        self.assertTrue(report["escalation_rate_is_a_feature"])

    def test_empty_draft_set_refuses_via_absence(self):
        # an empty draft set yields a stated empty rate, never a crash
        report = stability_report([])
        self.assertEqual(report["draft_count"], 0)
        self.assertIsNone(report["escalation_rate"])

    def test_report_stability_rounded(self):
        d = _draft(variants=[
            {"perturbation": "entity-removal", "changed": False},
            {"perturbation": "confounder-injection", "changed": False},
            {"perturbation": "severity-flip", "changed": True}])
        report = stability_report([d])
        self.assertEqual(report["drafts_checked"][0]["stability"],
                         round(2 / 3, 4))


class TestCensus(unittest.TestCase):
    def test_posture_all_false(self):
        c = census()
        self.assertTrue(all(v is False for v in c["posture"].values()))
        self.assertEqual(len(c["posture"]), 6)

    def test_vocabulary(self):
        c = census()
        self.assertEqual(c["perturbations"], 3)
        self.assertEqual(c["perturbation_ids"],
                         list(challengegate.PERTURBATIONS))
        self.assertEqual(c["stability_floor"],
                         challengegate.STABILITY_FLOOR)

    def test_adoption_stated(self):
        c = census()
        self.assertEqual(c["adopters"], ["packages/medgemma"])
        self.assertEqual(c["adopter_count"], 1)
        self.assertEqual(c["adopted_from_birth"], "wave 48 (ADR-0112)")
        self.assertIn("medgemma", c["adoption_scope"])


class TestVocabularyClosed(unittest.TestCase):
    def test_exact_three_attacks(self):
        self.assertEqual(challengegate.PERTURBATIONS, (
            "entity-removal", "confounder-injection", "severity-flip"))

    def test_version_and_adapter(self):
        self.assertEqual(challengegate.VERSION, "1.0.0")
        self.assertEqual(challengegate.ADAPTER, "stdlib-exact")


if __name__ == "__main__":
    unittest.main()
