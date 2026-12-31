"""Unit tests for reviewgate — the human-in-the-loop provenance rail
(ADR-0111). 26 tests."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
import reviewgate  # noqa: E402


def _output(**over):
    base = {
        "id": "demo-out-1",
        "text": "Some draft output.",
        "review": [
            {"kind": "citation-span", "claim_id": "claim-1",
             "source_id": "guideline-1", "excerpt_sha256": "abc123"},
        ],
    }
    base.update(over)
    return base


class TestVocabulary(unittest.TestCase):
    def test_closed_vocabulary(self):
        self.assertEqual(reviewgate.REVIEWABLE_KINDS,
                         ("citation-span", "computation",
                          "retrieval-binding"))

    def test_required_fields_are_data(self):
        self.assertEqual(
            reviewgate.KIND_REQUIRED_FIELDS["computation"],
            ("code", "inputs"))

    def test_census_posture(self):
        c = reviewgate.census()
        self.assertEqual(c["adapter"], "stdlib-exact")
        self.assertEqual(c["reviewable_kinds"], 3)
        self.assertTrue(all(v is False for v in c["posture"].values()))
        self.assertEqual(c["adopters"], ["packages/medgemma"])
        self.assertIn("ADR-0111", c["adopted_from_birth"])

    def test_scope_stated(self):
        self.assertIn("scope stated", reviewgate.census()
                      ["adoption_scope"])


class TestAssertReviewable(unittest.TestCase):
    def test_reviewable_passes(self):
        r = reviewgate.assert_reviewable(_output())
        self.assertTrue(r["reviewable"])
        self.assertEqual(r["kinds"], ["citation-span"])

    def test_all_kinds_pass(self):
        out = _output(review=[
            {"kind": "citation-span", "claim_id": "c1",
             "source_id": "s1", "excerpt_sha256": "abc"},
            {"kind": "computation", "code": "return 1", "inputs": {"x": 1}},
            {"kind": "retrieval-binding", "record_id": "r1",
             "record_sha256": "def"},
        ])
        r = reviewgate.assert_reviewable(out)
        self.assertEqual(r["kinds"], ["citation-span", "computation",
                                      "retrieval-binding"])

    def test_non_dict_refuses(self):
        with self.assertRaises(reviewgate.ReviewRefusal) as ctx:
            reviewgate.assert_reviewable("prose")
        self.assertIn("data, not prose", str(ctx.exception))

    def test_empty_text_refuses(self):
        with self.assertRaises(reviewgate.ReviewRefusal) as ctx:
            reviewgate.assert_reviewable(_output(text=""))
        self.assertIn("absence is not a value", str(ctx.exception))

    def test_missing_review_refuses_r46(self):
        with self.assertRaises(reviewgate.ReviewRefusal) as ctx:
            reviewgate.assert_reviewable(_output(review=None))
        self.assertIn("R4.6", str(ctx.exception))
        self.assertIn("unreviewable", str(ctx.exception))

    def test_empty_review_refuses(self):
        with self.assertRaises(reviewgate.ReviewRefusal):
            reviewgate.assert_reviewable(_output(review=[]))

    def test_non_list_review_refuses(self):
        with self.assertRaises(reviewgate.ReviewRefusal):
            reviewgate.assert_reviewable(_output(review="notalist"))

    def test_unknown_kind_refuses_naming_candidates(self):
        with self.assertRaises(reviewgate.ReviewRefusal) as ctx:
            reviewgate.assert_reviewable(_output(review=[
                {"kind": "vibes", "claim_id": "c"}]))
        self.assertIn("candidates", str(ctx.exception))
        self.assertIn("citation-span", str(ctx.exception))

    def test_missing_field_refuses_naming_field(self):
        with self.assertRaises(reviewgate.ReviewRefusal) as ctx:
            reviewgate.assert_reviewable(_output(review=[
                {"kind": "citation-span", "claim_id": "c1",
                 "source_id": "s1"}]))
        self.assertIn("excerpt_sha256", str(ctx.exception))

    def test_memory_source_refuses(self):
        with self.assertRaises(reviewgate.ReviewRefusal) as ctx:
            reviewgate.assert_reviewable(_output(review=[
                {"kind": "citation-span", "claim_id": "c1",
                 "source_id": "memory", "excerpt_sha256": "abc"}]))
        self.assertIn("memory", str(ctx.exception))
        self.assertIn("ungrounded", str(ctx.exception))


class TestComputationProvenance(unittest.TestCase):
    def test_replayable_passes(self):
        r = reviewgate.assert_computation_provenance(
            {"kind": "computation", "code": "return egfr",
             "inputs": {"creatinine": 1.2}})
        self.assertTrue(r["replayable"])

    def test_wrong_kind_refuses(self):
        with self.assertRaises(reviewgate.ReviewRefusal):
            reviewgate.assert_computation_provenance(
                {"kind": "citation-span"})

    def test_missing_code_refuses(self):
        with self.assertRaises(reviewgate.ReviewRefusal) as ctx:
            reviewgate.assert_computation_provenance(
                {"kind": "computation", "code": "", "inputs": {"x": 1}})
        self.assertIn("score without code", str(ctx.exception))

    def test_missing_inputs_refuses(self):
        with self.assertRaises(reviewgate.ReviewRefusal) as ctx:
            reviewgate.assert_computation_provenance(
                {"kind": "computation", "code": "return 1", "inputs": {}})
        self.assertIn("score without inputs", str(ctx.exception))

    def test_none_inputs_refuses(self):
        with self.assertRaises(reviewgate.ReviewRefusal):
            reviewgate.assert_computation_provenance(
                {"kind": "computation", "code": "return 1",
                 "inputs": None})


class TestRecordReview(unittest.TestCase):
    def test_four_eyes_passes(self):
        r = reviewgate.record_review("out-1", author="dr-amina",
                                     reviewer="dr-bello")
        self.assertTrue(r["reviewed"])
        self.assertEqual(r["reviewer"], "dr-bello")

    def test_author_is_reviewer_refuses(self):
        with self.assertRaises(reviewgate.ReviewRefusal) as ctx:
            reviewgate.record_review("out-1", author="dr-amina",
                                     reviewer="dr-amina")
        self.assertIn("four-eyes", str(ctx.exception))

    def test_unnamed_output_refuses(self):
        with self.assertRaises(reviewgate.ReviewRefusal):
            reviewgate.record_review("", author="a", reviewer="b")

    def test_unnamed_hands_refuses(self):
        with self.assertRaises(reviewgate.ReviewRefusal):
            reviewgate.record_review("out-1", author="", reviewer="b")


class TestReviewReport(unittest.TestCase):
    def test_report(self):
        outs = [
            _output(id="draft-a"),
            _output(id="draft-b", review=[
                {"kind": "computation", "code": "return 1",
                 "inputs": {"x": 1}}]),
        ]
        rep = reviewgate.review_report(outs)
        self.assertEqual(rep["output_count"], 2)
        self.assertEqual(rep["unreviewable"], 0)
        self.assertEqual(rep["kinds_seen"], ["citation-span",
                                             "computation"])
        self.assertIn("ADR-0111", rep["note"])

    def test_report_refuses_on_unreviewable(self):
        outs = [_output(id="draft-a"),
                _output(id="draft-b", review=None)]
        with self.assertRaises(reviewgate.ReviewRefusal):
            reviewgate.review_report(outs)

    def test_report_empty_set(self):
        rep = reviewgate.review_report([])
        self.assertEqual(rep["output_count"], 0)
        self.assertEqual(rep["kinds_seen"], [])


if __name__ == "__main__":
    unittest.main()


class TestFieldReviewReport(unittest.TestCase):
    def test_shape(self):
        from reviewgate import field_review_report
        r = field_review_report()
        self.assertEqual(r["engine"], "fieldreview:fieldreview@1.0.0")
        self.assertTrue(r["draft"])
        self.assertEqual(r["commits"], 0)
        self.assertEqual(len(r["field_sets"]), 3)
        self.assertEqual(r["adopted_from_birth"], "wave 62 (ADR-0126)")

    def test_census_through_gate(self):
        from reviewgate import field_review_report
        r = field_review_report()
        self.assertEqual(r["sample_census"]["reviewed"], 1)
        self.assertEqual(r["sample_census"]["unreviewed"], 4)
        self.assertTrue(r["comment_chain"]["intact"])
