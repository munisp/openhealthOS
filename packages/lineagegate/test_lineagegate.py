"""Tests for lineagegate — one orphan blocks publication."""

import unittest

import lineagegate


def _fact(fid="F-1", **kw):
    base = {"id": fid, "value": "pT2",
            "locator": {"source_version": "D3-rev2",
                        "field_path": "page-1/table/stage",
                        "processing_run": "run-2026-12-31-07",
                        "rule_or_model_version": "stage-rules@3",
                        "reviewer_action": "review-441"}}
    base.update(kw)
    return base


class TestRegistry(unittest.TestCase):
    def test_five_closed_locator_fields(self):
        self.assertEqual(len(lineagegate.LOCATOR_FIELDS), 5)

    def test_every_field_four_eyes(self):
        for entry in lineagegate.LOCATOR_FIELDS.values():
            self.assertGreaterEqual(len(entry["ratified_by"]), 2)

    def test_unknown_field_refuses_naming_candidates(self):
        with self.assertRaises(lineagegate.LineageError) as ctx:
            lineagegate.get_locator_field("vibes")
        self.assertIn("source_version", str(ctx.exception))


class TestDeclare(unittest.TestCase):
    def test_declared_fact(self):
        self.assertEqual(lineagegate.declare_fact(
            _fact())["status"], "DECLARED")

    def test_missing_link_refuses_naming_fact_and_field(self):
        fact = _fact("F-9")
        del fact["locator"]["reviewer_action"]
        with self.assertRaises(lineagegate.LineageError) as ctx:
            lineagegate.declare_fact(fact)
        self.assertIn("F-9", str(ctx.exception))
        self.assertIn("reviewer_action", str(ctx.exception))

    def test_no_locator_refuses_never_infers(self):
        with self.assertRaises(lineagegate.LineageError) as ctx:
            lineagegate.declare_fact({"id": "F-2", "value": "x"})
        self.assertIn("never inferred", str(ctx.exception))

    def test_embedded_source_text_refuses(self):
        with self.assertRaises(lineagegate.LineageError):
            lineagegate.declare_fact(
                _fact(source_text="the actual note text"))


class TestPublish(unittest.TestCase):
    def test_publish_all_resolvable(self):
        rep = lineagegate.publish([_fact("F-1"), _fact("F-2")],
                                  by="lin-joke", witness="lin-dami")
        self.assertEqual(rep["published"], ["F-1", "F-2"])
        self.assertEqual(rep["resolvable"], "100%")
        self.assertFalse(rep["overridden"])

    def test_one_orphan_blocks_naming_it(self):
        bad = _fact("F-7")
        del bad["locator"]["processing_run"]
        with self.assertRaises(lineagegate.LineageError) as ctx:
            lineagegate.publish([_fact("F-1"), bad],
                                by="a", witness="b")
        self.assertIn("F-7", str(ctx.exception))
        self.assertIn("blocked", str(ctx.exception))

    def test_self_publication_refuses(self):
        with self.assertRaises(lineagegate.LineageError):
            lineagegate.publish([_fact()], by="a", witness="a")


class TestVerify(unittest.TestCase):
    def test_orphans_named_with_pct(self):
        bad = _fact("F-7")
        del bad["locator"]["field_path"]
        rep = lineagegate.verify_lineage([_fact("F-1"), bad],
                                         reporter="a", auditor="b")
        self.assertEqual(rep["orphans"], ["F-7"])
        self.assertEqual(rep["resolvable_pct"], 50.0)

    def test_self_audit_refuses(self):
        with self.assertRaises(lineagegate.LineageError):
            lineagegate.verify_lineage([_fact()],
                                       reporter="a", auditor="a")


class TestPostureCensus(unittest.TestCase):
    def test_posture_seven_false(self):
        self.assertEqual(len(lineagegate.POSTURE), 7)
        self.assertFalse(any(lineagegate.POSTURE.values()))

    def test_census(self):
        c = lineagegate.census()
        self.assertEqual(c["locator_field_count"], 5)
        self.assertEqual(c["adopters"], ["packages/datasetforge"])


if __name__ == "__main__":
    unittest.main()
