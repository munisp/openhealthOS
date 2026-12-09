"""Tests for toxgate — the TxGemma ClinTox second-reader rail."""

import unittest

import toxgate
from toxgate import ToxError


class TestTasks(unittest.TestCase):
    def test_tasks_closed_data(self):
        self.assertEqual(sorted(toxgate.TASKS), ["clintox-toxicity"])
        task = toxgate.get_task("clintox-toxicity")
        self.assertEqual(task["labels"], ("toxic", "not-toxic"))

    def test_unknown_task_names_candidates(self):
        with self.assertRaises(ToxError) as ctx:
            toxgate.get_task("ld50-mouse")
        self.assertIn("clintox-toxicity", str(ctx.exception))


class TestThreshold(unittest.TestCase):
    def test_threshold_is_data(self):
        self.assertEqual(toxgate.TOX_THRESHOLD, 0.5)

    def test_zero_never_bites(self):
        with self.assertRaises(ToxError):
            toxgate.assert_tox_threshold(0)

    def test_one_never_passes(self):
        with self.assertRaises(ToxError):
            toxgate.assert_tox_threshold(1)

    def test_bool_refuses(self):
        with self.assertRaises(ToxError):
            toxgate.assert_tox_threshold(True)

    def test_prose_refuses(self):
        with self.assertRaises(ToxError):
            toxgate.assert_tox_threshold("half")

    def test_exact_floor_approves(self):
        self.assertTrue(toxgate.assert_tox_threshold(0.5))


class TestPosture(unittest.TestCase):
    def test_posture_flags_all_false(self):
        self.assertTrue(all(v is False for v in
                            toxgate.POSTURE.values()))
        self.assertEqual(len(toxgate.POSTURE), 9)

    def test_refused_dependencies_pinned(self):
        self.assertEqual(sorted(toxgate.REFUSED_DEPENDENCIES),
                         ["torch", "transformers"])

    def test_licence_never_vendored(self):
        self.assertIs(toxgate.LICENCE["vendored"], False)

    def test_prescribe_refuses(self):
        with self.assertRaises(ToxError):
            toxgate.prescribe()

    def test_dispense_refuses(self):
        with self.assertRaises(ToxError):
            toxgate.dispense()

    def test_confidence_refuses(self):
        with self.assertRaises(ToxError):
            toxgate.confidence_score()


class TestScreen(unittest.TestCase):
    def test_screen_draft_only(self):
        with self.assertRaises(ToxError):
            toxgate.screen("CCO", commit=True)

    def test_empty_smiles_refuses(self):
        with self.assertRaises(ToxError):
            toxgate.screen("")

    def test_screen_deterministic(self):
        a = toxgate.screen("CCO")
        b = toxgate.screen("CCO")
        self.assertEqual(a, b)
        self.assertEqual(a["threshold"], 0.5)
        self.assertIn(a["label"], ("toxic", "not-toxic"))
        self.assertIs(a["draft"], True)

    def test_live_without_weights_refuses(self):
        with self.assertRaises(ToxError) as ctx:
            toxgate.screen("CCO", adapter=toxgate.ADAPTER_LIVE)
        self.assertIn("weights absent", str(ctx.exception))

    def test_live_with_weights_stated_refusal(self):
        with self.assertRaises(ToxError) as ctx:
            toxgate.screen("CCO", adapter=toxgate.ADAPTER_LIVE,
                           weights_sha256="a" * 64)
        self.assertIn("live-adapter-unverified", str(ctx.exception))

    def test_unknown_adapter_refuses(self):
        with self.assertRaises(ToxError):
            toxgate.screen("CCO", adapter="magic-adapter")


class TestSecondReader(unittest.TestCase):
    def test_agreement_recorded(self):
        draft = toxgate.screen("CCO")
        review = toxgate.second_reader_review(
            "CCO", draft["label"], reviewer_id="gate-1",
            clinician_id="dr-amina")
        self.assertIs(review["agrees"], True)
        self.assertIs(review["escalated"], False)
        self.assertIs(review["overruled"], False)

    def test_disagreement_escalates_never_overrules(self):
        draft = toxgate.screen("CCO")
        other = ("not-toxic" if draft["label"] == "toxic"
                 else "toxic")
        review = toxgate.second_reader_review(
            "CCO", other, reviewer_id="gate-1",
            clinician_id="dr-amina")
        self.assertIs(review["agrees"], False)
        self.assertIs(review["escalated"], True)
        self.assertIs(review["overruled"], False)
        self.assertEqual(review["clinician_verdict"], other)

    def test_unknown_verdict_refuses(self):
        with self.assertRaises(ToxError) as ctx:
            toxgate.second_reader_review(
                "CCO", "maybe", reviewer_id="gate-1",
                clinician_id="dr-amina")
        self.assertIn("toxic", str(ctx.exception))

    def test_self_review_refuses(self):
        with self.assertRaises(ToxError):
            toxgate.second_reader_review(
                "CCO", "toxic", reviewer_id="dr-amina",
                clinician_id="dr-amina")

    def test_missing_ids_refuse(self):
        with self.assertRaises(ToxError):
            toxgate.second_reader_review("CCO", "toxic",
                                         reviewer_id="gate-1")
        with self.assertRaises(ToxError):
            toxgate.second_reader_review("CCO", "toxic",
                                         clinician_id="dr-amina")

    def test_smiles_never_stored_in_clear(self):
        review = toxgate.second_reader_review(
            "CCO", "toxic", reviewer_id="gate-1",
            clinician_id="dr-amina")
        self.assertNotIn("CCO", str(review))
        self.assertEqual(len(review["smiles_sha256"]), 64)


class TestCensus(unittest.TestCase):
    def test_census_shape(self):
        info = toxgate.census()
        self.assertEqual(info["package"], "toxgate")
        self.assertEqual(info["version"], "1.0.0")
        self.assertEqual(info["tasks"], ["clintox-toxicity"])
        self.assertEqual(info["labels"], ["not-toxic", "toxic"])
        self.assertEqual(info["threshold"], 0.5)
        self.assertEqual(info["adopters"], ["packages/medgemma"])
        self.assertEqual(info["adopter_count"], 1)
        self.assertEqual(info["adopted_from_birth"],
                         "wave 52 (ADR-0116)")
        self.assertEqual(info["seed"], 20261210)
        self.assertEqual(info["temperature"], 0.0)


if __name__ == "__main__":
    unittest.main()
