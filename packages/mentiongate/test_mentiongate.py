"""Tests for mentiongate — context is never inferred."""

import unittest

import mentiongate


def _mention(**kw):
    base = {"concept": "hypertension", "experiencer": "patient",
            "assertion": "affirmed", "certainty": "confirmed",
            "source_span": [10, 22]}
    base.update(kw)
    return base


class TestRegistries(unittest.TestCase):
    def test_closed_sets(self):
        self.assertEqual(len(mentiongate.ASSERTIONS), 4)
        self.assertEqual(len(mentiongate.EXPERIENCERS), 3)
        self.assertEqual(len(mentiongate.CERTAINTIES), 3)

    def test_every_entry_four_eyes(self):
        for reg in (mentiongate.ASSERTIONS,
                    mentiongate.EXPERIENCERS,
                    mentiongate.CERTAINTIES):
            for entry in reg.values():
                self.assertGreaterEqual(len(entry["ratified_by"]), 2)

    def test_unknown_refuses_naming_candidates(self):
        with self.assertRaises(mentiongate.MentionError) as ctx:
            mentiongate.get_assertion("maybe")
        self.assertIn("affirmed", str(ctx.exception))

    def test_unratified_refuses(self):
        ghost = {"x": {"name": "x", "ratified_by": ("one",)}}
        with self.assertRaises(mentiongate.MentionError) as ctx:
            mentiongate.get_assertion("x", ghost)
        self.assertIn("four eyes", str(ctx.exception))


class TestClassify(unittest.TestCase):
    def test_declared_mention_classifies(self):
        cls = mentiongate.classify_mention(_mention())
        self.assertEqual(cls["status"], "CLASSIFIED")

    def test_missing_field_refuses_naming_it(self):
        m = _mention()
        del m["certainty"]
        with self.assertRaises(mentiongate.MentionError) as ctx:
            mentiongate.classify_mention(m)
        self.assertIn("certainty", str(ctx.exception))

    def test_bad_span_refuses(self):
        for span in ([5, 5], [9, 3], [-1, 3], [True, 3], "10-22"):
            with self.assertRaises(mentiongate.MentionError):
                mentiongate.classify_mention(
                    _mention(source_span=span))

    def test_unknown_assertion_refuses(self):
        with self.assertRaises(mentiongate.MentionError):
            mentiongate.classify_mention(_mention(assertion="kinda"))


class TestPatientFact(unittest.TestCase):
    def test_affirmed_confirmed_patient_counts(self):
        self.assertTrue(mentiongate.counts_as_patient_fact(_mention()))

    def test_negated_never_counts(self):
        self.assertFalse(mentiongate.counts_as_patient_fact(
            _mention(assertion="negated")))

    def test_family_history_never_counts(self):
        self.assertFalse(mentiongate.counts_as_patient_fact(
            _mention(concept="breast cancer",
                     experiencer="family-member")))

    def test_suspected_never_counts(self):
        self.assertFalse(mentiongate.counts_as_patient_fact(
            _mention(assertion="suspected")))

    def test_historical_never_counts(self):
        self.assertFalse(mentiongate.counts_as_patient_fact(
            _mention(assertion="historical")))

    def test_probable_never_counts(self):
        self.assertFalse(mentiongate.counts_as_patient_fact(
            _mention(certainty="probable")))


class TestVerify(unittest.TestCase):
    def _fixtures(self):
        return [_mention(),
                _mention(concept="diabetes", assertion="negated",
                         source_span=[40, 48]),
                _mention(concept="breast cancer",
                         experiencer="family-member",
                         source_span=[60, 73]),
                _mention(concept="tuberculosis",
                         assertion="suspected",
                         certainty="probable",
                         source_span=[90, 102])]

    def test_report(self):
        rep = mentiongate.verify_mentions(self._fixtures(),
                                          reporter="mex-ngozi",
                                          auditor="mex-emeka")
        self.assertEqual(rep["total"], 4)
        self.assertEqual(rep["patient_facts"], ["hypertension"])
        self.assertEqual(len(rep["held_out"]), 3)
        self.assertFalse(rep["overridden"])

    def test_self_audit_refuses(self):
        with self.assertRaises(mentiongate.MentionError):
            mentiongate.verify_mentions(self._fixtures(),
                                        reporter="a", auditor="a")

    def test_empty_refuses(self):
        with self.assertRaises(mentiongate.MentionError):
            mentiongate.verify_mentions([], reporter="a", auditor="b")


class TestPostureCensus(unittest.TestCase):
    def test_posture_seven_false(self):
        self.assertEqual(len(mentiongate.POSTURE), 7)
        self.assertFalse(any(mentiongate.POSTURE.values()))

    def test_census(self):
        c = mentiongate.census()
        self.assertEqual(c["assertion_count"], 4)
        self.assertEqual(c["experiencer_count"], 3)
        self.assertEqual(c["certainty_count"], 3)
        self.assertEqual(c["adopters"], ["packages/mednlp"])


if __name__ == "__main__":
    unittest.main()
