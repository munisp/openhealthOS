"""protogate tests (ADR-0140)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "trialmatch"))

import protogate  # noqa: E402
import trialmatch  # noqa: E402

DOC = ("PROTOCOL NCT-DEMO-80 version 3\n"
       "Inclusion: participants must have dementia and be aged 80 "
       "or over at enrolment.\n"
       "Exclusion: participants with delirium are excluded.\n"
       "Endpoint: change in MMSE at 12 weeks.\n")

Q_AGE = "aged 80 or over"
SPAN_AGE = [DOC.index(Q_AGE), DOC.index(Q_AGE) + len(Q_AGE)]
Q_DEL = "participants with delirium are excluded"
SPAN_DEL = [DOC.index(Q_DEL), DOC.index(Q_DEL) + len(Q_DEL)]


def _candidates():
    return [
        protogate.declare_candidate(
            DOC, "inclusion",
            {"field": "age", "op": "gte", "value": 80},
            Q_AGE, SPAN_AGE),
        protogate.declare_candidate(
            DOC, "exclusion",
            {"field": "has_delirium", "op": "eq", "value": True},
            Q_DEL, SPAN_DEL),
    ]


class TestKinds(unittest.TestCase):
    def test_kinds_closed_four_eyes(self):
        for k in protogate.SECTION_KINDS:
            self.assertGreaterEqual(
                len(protogate.get_kind(k)["ratified_by"]), 2)

    def test_unknown_kind_refuses(self):
        with self.assertRaises(protogate.ProtoError) as ctx:
            protogate.get_kind("vibe")
        self.assertIn("candidates", str(ctx.exception))

    def test_unratified_refuses(self):
        ghost = dict(protogate.SECTION_KINDS)
        ghost["vibe"] = {"name": "v", "ratified_by": ("one",)}
        with self.assertRaises(protogate.ProtoError):
            protogate.get_kind("vibe", ghost)


class TestDeclare(unittest.TestCase):
    def test_draft_with_verbatim_quote(self):
        c = _candidates()[0]
        self.assertEqual(c["status"], "DRAFT")
        self.assertEqual(DOC[c["span"][0]:c["span"][1]], c["quote"])

    def test_paraphrase_refuses(self):
        with self.assertRaises(protogate.ProtoError) as ctx:
            protogate.declare_candidate(
                DOC, "inclusion",
                {"field": "age", "op": "gte", "value": 80},
                "aged eighty or over", [0, 5])
        self.assertIn("paraphrase", str(ctx.exception))

    def test_bad_span_refuses(self):
        with self.assertRaises(protogate.ProtoError):
            protogate.declare_candidate(
                DOC, "inclusion",
                {"field": "age", "op": "gte", "value": 80},
                Q_AGE, [10, 5])

    def test_bad_op_refuses(self):
        with self.assertRaises(protogate.ProtoError) as ctx:
            protogate.declare_candidate(
                DOC, "inclusion",
                {"field": "age", "op": "maybe", "value": 80},
                Q_AGE, SPAN_AGE)
        self.assertIn("unsupported op", str(ctx.exception))

    def test_digest_deterministic(self):
        self.assertEqual(protogate.extract_digest(_candidates()),
                         protogate.extract_digest(_candidates()))


class TestApproveImport(unittest.TestCase):
    def test_import_refuses_naming_unapproved(self):
        cands = protogate.approve(_candidates(), 0, reviewer="r1")
        with self.assertRaises(protogate.ProtoError) as ctx:
            protogate.import_criteria(
                cands, protocol_id="NCT-DEMO-80",
                protocol_version="3")
        self.assertIn("[1]", str(ctx.exception))

    def test_approval_requires_named_reviewer(self):
        with self.assertRaises(protogate.ProtoError):
            protogate.approve(_candidates(), 0, reviewer="")

    def test_bad_index_refuses(self):
        with self.assertRaises(protogate.ProtoError):
            protogate.approve(_candidates(), 9, reviewer="r1")

    def test_full_import_registers_through_trialmatch(self):
        cands = protogate.approve(_candidates(), 0, reviewer="r1")
        cands = protogate.approve(cands, 1, reviewer="r2")
        imp = protogate.import_criteria(
            cands, protocol_id="NCT-DEMO-80",
            protocol_version="3")
        self.assertEqual(imp["status"], "IMPORTED")
        reg = trialmatch.TrialRegistry()
        reg.register("NCT-DEMO-80",
                     protocol_version=imp["protocol_version"],
                     inclusion=imp["inclusion"],
                     exclusion=imp["exclusion"],
                     site="lagos", ratified_by=("r1", "r2"))
        out = trialmatch.screen(
            reg, "NCT-DEMO-80",
            {"P-1": {"age": 81, "has_delirium": False},
             "P-2": {"age": 81, "has_delirium": True}})
        self.assertEqual(out[0]["verdict"], "eligible")
        self.assertEqual(out[1]["verdict"], "excluded")
        self.assertEqual(out[0]["protocol_version"], "3")


class TestPostureCensus(unittest.TestCase):
    def test_posture_all_false(self):
        self.assertFalse(any(protogate.POSTURE.values()))

    def test_census(self):
        c = protogate.census()
        self.assertEqual(c["package"], "protogate")
        self.assertEqual(c["kind_count"], 4)
        self.assertEqual(c["adopter_count"], 1)
        self.assertFalse(any(c["posture"].values()))


if __name__ == "__main__":
    unittest.main()
