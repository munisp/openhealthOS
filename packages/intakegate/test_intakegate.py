"""Tests for intakegate — every refusal names its reason."""

import unittest

import intakegate


def _item(source_id="D1", disposition="accepted", **kw):
    base = {"source_id": source_id, "facility": "lagos-university-th",
            "format": "pdf", "disposition": disposition}
    base.update(kw)
    return base


class TestRegistry(unittest.TestCase):
    def test_five_closed_dispositions(self):
        self.assertEqual(len(intakegate.DISPOSITIONS), 5)

    def test_every_disposition_four_eyes(self):
        for entry in intakegate.DISPOSITIONS.values():
            self.assertGreaterEqual(len(entry["ratified_by"]), 2)

    def test_unknown_disposition_refuses_naming_candidates(self):
        with self.assertRaises(intakegate.IntakeError) as ctx:
            intakegate.get_disposition("shredded")
        self.assertIn("accepted", str(ctx.exception))

    def test_unratified_refuses(self):
        ghost = {"x": {"name": "x", "ratified_by": ("one",)}}
        with self.assertRaises(intakegate.IntakeError) as ctx:
            intakegate.get_disposition("x", ghost)
        self.assertIn("four eyes", str(ctx.exception))

    def test_bool_prose_refuse(self):
        for bad in (True, 7, "", "   "):
            with self.assertRaises(intakegate.IntakeError):
                intakegate.get_disposition(bad)


class TestRecordItem(unittest.TestCase):
    def test_declared_item_records(self):
        rec = intakegate.record_item(_item())
        self.assertEqual(rec["status"], "RECORDED")

    def test_missing_field_refuses_naming_it(self):
        item = _item()
        del item["facility"]
        with self.assertRaises(intakegate.IntakeError) as ctx:
            intakegate.record_item(item)
        self.assertIn("facility", str(ctx.exception))

    def test_duplicate_requires_evidence_ref(self):
        with self.assertRaises(intakegate.IntakeError) as ctx:
            intakegate.record_item(_item("D2", "duplicate"))
        self.assertIn("second vote", str(ctx.exception))

    def test_duplicate_with_ref_records(self):
        rec = intakegate.record_item(_item("D2", "duplicate",
                                           evidence_ref="D1"))
        self.assertEqual(rec["evidence_ref"], "D1")

    def test_identity_hold_never_auto_merges(self):
        with self.assertRaises(intakegate.IntakeError) as ctx:
            intakegate.record_item(_item("D5", "identity-hold",
                                         merged=True))
        self.assertIn("never auto-merge", str(ctx.exception))

    def test_unknown_disposition_refuses(self):
        with self.assertRaises(intakegate.IntakeError):
            intakegate.record_item(_item(disposition="vanished"))


class TestReport(unittest.TestCase):
    def _scenario(self):
        return [_item("D1"), _item("D3"), _item("D4"),
                _item("D2", "duplicate", evidence_ref="D1"),
                _item("D5", "identity-hold")]

    def test_full_accounting(self):
        rep = intakegate.intake_report(self._scenario(),
                                       reporter="ink-bola",
                                       auditor="ink-chidi")
        self.assertEqual(rep["total"], 5)
        self.assertEqual(rep["accepted"], 3)
        self.assertEqual(sorted(rep["exceptions"]), ["D2", "D5"])
        self.assertEqual(rep["duplicate_links"], {"D2": "D1"})
        self.assertTrue(rep["explained"])
        self.assertFalse(rep["overridden"])

    def test_self_audit_refuses(self):
        with self.assertRaises(intakegate.IntakeError) as ctx:
            intakegate.intake_report(self._scenario(),
                                     reporter="ink-bola",
                                     auditor="ink-bola")
        self.assertIn("four eyes", str(ctx.exception))

    def test_empty_items_refuse(self):
        with self.assertRaises(intakegate.IntakeError):
            intakegate.intake_report([], reporter="a", auditor="b")

    def test_counts_reconcile(self):
        rep = intakegate.intake_report(self._scenario(),
                                       reporter="a", auditor="b")
        self.assertEqual(sum(rep["counts"].values()), rep["total"])


class TestPostureCensus(unittest.TestCase):
    def test_posture_seven_false(self):
        self.assertEqual(len(intakegate.POSTURE), 7)
        self.assertFalse(any(intakegate.POSTURE.values()))

    def test_census(self):
        c = intakegate.census()
        self.assertEqual(c["disposition_count"], 5)
        self.assertEqual(c["adopters"], ["packages/docintel"])
        self.assertIn("wave 69", c["adopted_from_birth"])


if __name__ == "__main__":
    unittest.main()
