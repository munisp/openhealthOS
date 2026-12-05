"""Determinism and posture tests for the imgfinding rail (ADR-0104)."""

from __future__ import annotations

import hashlib
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))

import imgfinding  # noqa: E402

BYTES = hashlib.sha256(b"imgfinding-test-cxr-0117").digest() * 4


def _source():
    return imgfinding.make_source_image(
        "cxr-0117", BYTES, modality="chest-xray")


def _proposed():
    return imgfinding.propose_finding(
        _source(), "cxr-consolidation",
        proposer="dr-amina", laterality="right")


class TestSourceImage(unittest.TestCase):
    def test_digest_and_shape(self):
        src = _source()
        self.assertEqual(src["sha256"],
                         hashlib.sha256(BYTES).hexdigest())
        self.assertEqual(src["byte_len"], len(BYTES))
        self.assertEqual(src["modality"], "chest-xray")

    def test_empty_bytes_refuse(self):
        with self.assertRaises(imgfinding.ImgRefusal) as ctx:
            imgfinding.make_source_image(
                "cxr-empty", b"", modality="chest-xray")
        self.assertIn("absence is not evidence", str(ctx.exception))

    def test_unknown_modality_refuses_naming_candidates(self):
        with self.assertRaises(imgfinding.ImgRefusal) as ctx:
            imgfinding.make_source_image(
                "img-x", b"bytes", modality="ultrasound")
        msg = str(ctx.exception)
        self.assertIn("never sniffed", msg)
        self.assertIn("chest-xray", msg)


class TestProposeAndRatify(unittest.TestCase):
    def test_proposed_is_draft(self):
        f = _proposed()
        self.assertEqual(f["status"], "proposed")
        self.assertEqual(f["source_sha256"],
                         hashlib.sha256(BYTES).hexdigest())
        self.assertEqual(len(f["finding_id"]), 64)

    def test_unknown_code_refuses_naming_candidates(self):
        with self.assertRaises(imgfinding.ImgRefusal) as ctx:
            imgfinding.propose_finding(
                _source(), "cxr-mass", proposer="dr-amina",
                laterality="right")
        msg = str(ctx.exception)
        self.assertIn("never freeform", msg)
        self.assertIn("cxr-consolidation", msg)

    def test_modality_mismatch_refuses_naming_both(self):
        with self.assertRaises(imgfinding.ImgRefusal) as ctx:
            imgfinding.propose_finding(
                _source(), "fundus-diabetic-retinopathy",
                proposer="dr-amina", laterality="not-applicable")
        msg = str(ctx.exception)
        self.assertIn("fundus", msg)
        self.assertIn("chest-xray", msg)

    def test_laterality_none_refuses(self):
        with self.assertRaises(imgfinding.ImgRefusal) as ctx:
            imgfinding.propose_finding(
                _source(), "cxr-consolidation",
                proposer="dr-amina", laterality=None)
        self.assertIn("never guessed", str(ctx.exception))

    def test_self_ratify_refuses(self):
        with self.assertRaises(imgfinding.ImgRefusal) as ctx:
            imgfinding.ratify_finding(_proposed(), approver="dr-amina")
        self.assertIn("never ratifies", str(ctx.exception))

    def test_four_eyes_ratify_then_export(self):
        ratified = imgfinding.ratify_finding(_proposed(),
                                             approver="dr-bello")
        self.assertEqual(ratified["status"], "ratified")
        out = imgfinding.export_findings([ratified])
        self.assertEqual(out["count"], 1)
        self.assertFalse(out["empty"])

    def test_export_refuses_draft_naming_code(self):
        with self.assertRaises(imgfinding.ImgRefusal) as ctx:
            imgfinding.export_findings([_proposed()])
        msg = str(ctx.exception)
        self.assertIn("draft is not a diagnosis", msg)
        self.assertIn("cxr-consolidation", msg)


class TestBinding(unittest.TestCase):
    def test_binding_verifies_byte_exact(self):
        v = imgfinding.verify_binding(_proposed(), BYTES)
        self.assertEqual(v["binding"], "verified")
        self.assertEqual(v["byte_len"], len(BYTES))

    def test_fabricated_binding_refuses_naming_ref(self):
        tampered = b"tampered" + BYTES
        with self.assertRaises(imgfinding.ImgRefusal) as ctx:
            imgfinding.verify_binding(_proposed(), tampered)
        msg = str(ctx.exception)
        self.assertIn("cxr-0117", msg)
        self.assertIn("checksum is the contract", msg)


class TestStatedRefusalsAndCensus(unittest.TestCase):
    def test_confidence_and_fetch_refuse(self):
        for fn, args in ((imgfinding.confidence_score, (_proposed(),)),
                         (imgfinding.fetch_image, ("cxr-0117",))):
            with self.assertRaises(imgfinding.ImgRefusal):
                fn(*args)

    def test_census_posture_all_false(self):
        c = imgfinding.census()
        self.assertEqual(c["adapter"], "stdlib-exact")
        self.assertEqual(c["codes"], 6)
        self.assertEqual(c["posture"],
                         {"draft_is_diagnosis": False,
                          "confidence_scored": False,
                          "unbound_finding": False,
                          "fetches_images": False,
                          "laterality_guessed": False})
        self.assertEqual(c["adopters"], ["packages/medgemma"])
        self.assertEqual(c["adopter_count"], 1)
        self.assertEqual(c["adopted_from_birth"],
                         "wave 40 (ADR-0104)")

    def test_empty_export_is_stated(self):
        out = imgfinding.export_findings([])
        self.assertTrue(out["empty"])
        self.assertEqual(out["count"], 0)


if __name__ == "__main__":
    unittest.main()
