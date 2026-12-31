"""Tests for evidencegate — conflicts are held, never smoothed."""

import unittest

import evidencegate


def _proposal(**kw):
    base = {"field": "stage",
            "candidates": [
                {"value": "pT1", "source": "D1"},
                {"value": "pT1", "source": "D1"},  # the copy D2
                {"value": "pT2", "source": "D3"}]}
    base.update(kw)
    return evidencegate.propose_fact(
        base.pop("field"), base.pop("candidates"), **base)


class TestRegistry(unittest.TestCase):
    def test_four_closed_decisions(self):
        self.assertEqual(len(evidencegate.DECISIONS), 4)

    def test_every_decision_four_eyes(self):
        for entry in evidencegate.DECISIONS.values():
            self.assertGreaterEqual(len(entry["ratified_by"]), 2)

    def test_unknown_decision_refuses_naming_candidates(self):
        with self.assertRaises(evidencegate.EvidenceError) as ctx:
            evidencegate.get_decision("guess")
        self.assertIn("accept", str(ctx.exception))


class TestPropose(unittest.TestCase):
    def test_copy_collapses_to_one_citation(self):
        p = _proposal()
        self.assertEqual(len(p["candidates"]), 2)
        self.assertEqual([c["source"] for c in p["candidates"]],
                         ["D1", "D3"])

    def test_conflict_stays_pending(self):
        self.assertEqual(_proposal()["status"], "PENDING")

    def test_single_value_is_draft(self):
        p = evidencegate.propose_fact(
            "grade", [{"value": "G2", "source": "D9"}])
        self.assertEqual(p["status"], "DRAFT")

    def test_empty_candidates_refuse(self):
        with self.assertRaises(evidencegate.EvidenceError):
            evidencegate.propose_fact("stage", [])

    def test_candidate_without_source_refuses(self):
        with self.assertRaises(evidencegate.EvidenceError) as ctx:
            evidencegate.propose_fact(
                "stage", [{"value": "pT1"}])
        self.assertIn("proof obligation", str(ctx.exception))


class TestDecide(unittest.TestCase):
    def test_decision_records_reason_and_revision(self):
        p = _proposal()
        d = evidencegate.decide(p, decision="correct", by="evd-kemi",
                                witness="evd-seun",
                                reason="addendum D3 explicitly documents pT2",
                                new_value="pT2")
        self.assertEqual(d["status"], "DECIDED")
        self.assertEqual(d["revision"], 1)
        self.assertEqual(d["decided_value"], "pT2")
        self.assertEqual(len(d["history"]), 1)

    def test_reason_required(self):
        with self.assertRaises(evidencegate.EvidenceError) as ctx:
            evidencegate.decide(_proposal(), decision="defer",
                                  by="a", witness="b", reason="  ")
        self.assertIn("without a reason", str(ctx.exception))

    def test_self_review_refuses(self):
        with self.assertRaises(evidencegate.EvidenceError) as ctx:
            evidencegate.decide(_proposal(), decision="defer",
                                  by="a", witness="a", reason="r")
        self.assertIn("self-review", str(ctx.exception))

    def test_accept_requires_single_value(self):
        with self.assertRaises(evidencegate.EvidenceError) as ctx:
            evidencegate.decide(_proposal(), decision="accept",
                                  by="a", witness="b", reason="r")
        self.assertIn("PENDING", str(ctx.exception))

    def test_correct_requires_new_value(self):
        with self.assertRaises(evidencegate.EvidenceError):
            evidencegate.decide(_proposal(), decision="correct",
                                  by="a", witness="b", reason="r")

    def test_prior_value_superseded_never_erased(self):
        p = _proposal()
        d1 = evidencegate.decide(p, decision="correct", by="a",
                                 witness="b", reason="r1",
                                 new_value="pT2")
        d2 = evidencegate.decide(d1, decision="correct", by="a",
                                 witness="b", reason="r2",
                                 new_value="pT3")
        self.assertEqual(d2["history"][-1]["superseded_value"], "pT2")
        self.assertEqual(d2["decided_value"], "pT3")

    def test_defer_keeps_pending(self):
        d = evidencegate.decide(_proposal(), decision="defer",
                                by="a", witness="b", reason="r")
        self.assertEqual(d["status"], "PENDING")


class TestVerifyRevision(unittest.TestCase):
    def test_stale_edit_refuses_naming_current(self):
        d = evidencegate.decide(_proposal(), decision="correct",
                                by="a", witness="b", reason="r",
                                new_value="pT2")
        with self.assertRaises(evidencegate.EvidenceError) as ctx:
            evidencegate.verify_revision(d, expected_revision=0)
        self.assertIn("revision 1", str(ctx.exception))

    def test_matching_revision_passes(self):
        p = _proposal()
        self.assertFalse(evidencegate.verify_revision(
            p, expected_revision=0)["conflict"])


class TestVerifyConflicts(unittest.TestCase):
    def test_pending_named_never_auto_resolved(self):
        rep = evidencegate.verify_conflicts(
            [_proposal()], reporter="a", auditor="b")
        self.assertEqual(rep["pending"], ["stage"])
        self.assertFalse(rep["auto_resolved"])
        self.assertFalse(rep["overridden"])

    def test_self_audit_refuses(self):
        with self.assertRaises(evidencegate.EvidenceError):
            evidencegate.verify_conflicts([_proposal()],
                                          reporter="a", auditor="a")


class TestPostureCensus(unittest.TestCase):
    def test_posture_seven_false(self):
        self.assertEqual(len(evidencegate.POSTURE), 7)
        self.assertFalse(any(evidencegate.POSTURE.values()))

    def test_census(self):
        c = evidencegate.census()
        self.assertEqual(c["decision_count"], 4)
        self.assertEqual(c["adopters"], ["packages/adjudicator"])


if __name__ == "__main__":
    unittest.main()
