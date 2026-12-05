"""GroundCite suite (ADR-0102)."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

import groundcite  # noqa: E402

MALARIA_TEXT = (
    "Artemether-lumefantrine is the first-line treatment for "
    "uncomplicated Plasmodium falciparum malaria in adults and "
    "children weighing 5 kg or more. Parenteral artesunate is the "
    "treatment of choice for severe malaria."
)
HTN_TEXT = (
    "Amlodipine 5 mg once daily is the recommended first-line agent "
    "for newly diagnosed essential hypertension in adults without "
    "compelling indications."
)


def _sources():
    return [
        groundcite.make_source(
            "ng-malaria-guideline-2024", MALARIA_TEXT,
            title="National Malaria Treatment Guideline",
            publisher="Federal Ministry of Health"),
        groundcite.make_source(
            "ministry-htn-protocol-2025", HTN_TEXT,
            title="Hypertension Management Protocol",
            publisher="State Ministry of Health"),
    ]


def _refset():
    return groundcite.make_reference_set(
        "ministry-guidelines-v1", _sources(), owner="packages/groundcite")


class TestAdapterDeclaration(unittest.TestCase):
    def test_adapter_is_stdlib_exact(self):
        self.assertEqual(groundcite.ADAPTER, "stdlib-exact")

    def test_posture_flags_false(self):
        self.assertFalse(groundcite.APPROXIMATE_GROUNDING)
        self.assertFalse(groundcite.FETCHES_REFERENCES)
        self.assertFalse(groundcite.EVIDENCE_PARAPHRASED)
        self.assertFalse(groundcite.GENERATES_CONFIDENCE)

    def test_no_randomness_no_seed(self):
        self.assertFalse(hasattr(groundcite, "SEED"))


class TestSourcesAndSets(unittest.TestCase):
    def test_source_digest_pinned(self):
        src = _sources()[0]
        self.assertEqual(len(src["sha256"]), 64)
        self.assertEqual(src["char_len"], len(MALARIA_TEXT))

    def test_empty_text_refuses(self):
        with self.assertRaises(groundcite.CiteRefusal):
            groundcite.make_source("x", "", title="t", publisher="p")

    def test_empty_id_refuses(self):
        with self.assertRaises(groundcite.CiteRefusal):
            groundcite.make_source("", MALARIA_TEXT, title="t",
                                   publisher="p")

    def test_empty_set_refuses(self):
        with self.assertRaises(groundcite.CiteRefusal) as ctx:
            groundcite.make_reference_set("empty-set", [])
        self.assertIn("absence is not a value", str(ctx.exception))

    def test_duplicate_source_refuses(self):
        srcs = _sources()
        with self.assertRaises(groundcite.CiteRefusal):
            groundcite.make_reference_set("dup", [srcs[0], srcs[0]])

    def test_set_digest_deterministic(self):
        a = groundcite.make_reference_set("s", _sources())
        b = groundcite.make_reference_set("s", list(reversed(_sources())))
        self.assertEqual(a["set_digest"], b["set_digest"])

    def test_set_digest_moves_with_text(self):
        a = groundcite.make_reference_set("s", _sources())
        changed = _sources()
        changed[0] = groundcite.make_source(
            "ng-malaria-guideline-2024", MALARIA_TEXT + " ",
            title="t", publisher="p")
        b = groundcite.make_reference_set("s", changed)
        self.assertNotEqual(a["set_digest"], b["set_digest"])


class TestCitations(unittest.TestCase):
    def test_make_and_verify_byte_exact(self):
        refset = _refset()
        src = _sources()[0]
        start = MALARIA_TEXT.index("Artemether-lumefantrine")
        end = start + len("Artemether-lumefantrine")
        cit = groundcite.make_citation(src, "claim-1", start, end)
        verdict = groundcite.verify_citation(refset, cit)
        self.assertTrue(verdict["verified"])
        self.assertEqual(verdict["excerpt"], "Artemether-lumefantrine")

    def test_fabricated_excerpt_refuses(self):
        refset = _refset()
        src = _sources()[0]
        cit = groundcite.make_citation(src, "claim-1", 0, 10)
        cit["excerpt_sha256"] = "0" * 64  # forged
        with self.assertRaises(groundcite.CiteRefusal) as ctx:
            groundcite.verify_citation(refset, cit)
        self.assertIn("fabricated citation", str(ctx.exception))
        self.assertIn("[0, 10)", str(ctx.exception))

    def test_shifted_span_refuses(self):
        """A citation minted over one span but claiming another is a
        fabrication — the digest does not match the claimed bytes."""
        refset = _refset()
        src = _sources()[0]
        cit = groundcite.make_citation(src, "claim-1", 0, 10)
        cit["start"], cit["end"] = 5, 15  # moved after minting
        with self.assertRaises(groundcite.CiteRefusal):
            groundcite.verify_citation(refset, cit)

    def test_unknown_source_refuses_naming_candidates(self):
        refset = _refset()
        cit = {"claim_id": "c", "source_id": "who-phantom-2099",
               "start": 0, "end": 5, "excerpt_sha256": "a" * 64}
        with self.assertRaises(groundcite.CiteRefusal) as ctx:
            groundcite.verify_citation(refset, cit)
        self.assertIn("who-phantom-2099", str(ctx.exception))
        self.assertIn("ng-malaria-guideline-2024", str(ctx.exception))

    def test_zero_length_span_refuses(self):
        src = _sources()[0]
        with self.assertRaises(groundcite.CiteRefusal) as ctx:
            groundcite.make_citation(src, "claim-1", 7, 7)
        self.assertIn("absence is not a passage", str(ctx.exception))

    def test_out_of_bounds_refuses(self):
        src = _sources()[0]
        with self.assertRaises(groundcite.CiteRefusal):
            groundcite.make_citation(src, "claim-1", 0, len(MALARIA_TEXT) + 1)

    def test_bool_bounds_refuse(self):
        src = _sources()[0]
        with self.assertRaises(groundcite.CiteRefusal):
            groundcite.make_citation(src, "claim-1", True, 10)

    def test_missing_key_refuses(self):
        refset = _refset()
        with self.assertRaises(groundcite.CiteRefusal):
            groundcite.verify_citation(refset, {"claim_id": "c"})

    def test_malformed_digest_refuses(self):
        refset = _refset()
        cit = {"claim_id": "c", "source_id": "ng-malaria-guideline-2024",
               "start": 0, "end": 4, "excerpt_sha256": "XYZ"}
        with self.assertRaises(groundcite.CiteRefusal):
            groundcite.verify_citation(refset, cit)


class TestVerifyAnswer(unittest.TestCase):
    def _answer(self):
        srcs = _sources()
        s1 = MALARIA_TEXT.index("first-line treatment")
        s2 = HTN_TEXT.index("Amlodipine 5 mg once daily")
        return {
            "claims": [
                {"id": "claim-1", "text": "AL is first-line",
                 "citations": [groundcite.make_citation(
                     srcs[0], "claim-1", s1, s1 + len("first-line treatment"))]},
                {"id": "claim-2", "text": "Amlodipine first-line",
                 "citations": [groundcite.make_citation(
                     srcs[1], "claim-2", s2,
                     s2 + len("Amlodipine 5 mg once daily"))]},
                {"id": "claim-3", "text": "Ungrounded claim",
                 "citations": []},
            ]
        }

    def test_coverage_honest_fraction(self):
        report = groundcite.verify_answer(_refset(), self._answer())
        self.assertEqual(report["claims_total"], 3)
        self.assertEqual(report["claims_supported"], 2)
        self.assertEqual(report["coverage"], "2/3")
        self.assertEqual(report["ungrounded"], ["claim-3"])
        self.assertEqual(len(report["citations"]), 2)
        self.assertEqual(report["verdict"], "verified")

    def test_no_confidence_anywhere(self):
        report = groundcite.verify_answer(_refset(), self._answer())
        for key in report:
            self.assertNotIn("confidence", key)
            self.assertNotIn("score", key)

    def test_empty_answer_stated(self):
        report = groundcite.verify_answer(_refset(), {"claims": []})
        self.assertTrue(report["empty"])
        self.assertEqual(report["verdict"], "stated-empty")

    def test_fabrication_refuses_whole_verification(self):
        answer = self._answer()
        answer["claims"][0]["citations"][0]["excerpt_sha256"] = "f" * 64
        with self.assertRaises(groundcite.CiteRefusal):
            groundcite.verify_answer(_refset(), answer)


class TestStatedRefusals(unittest.TestCase):
    def test_fetch_refuses(self):
        with self.assertRaises(groundcite.CiteRefusal) as ctx:
            groundcite.fetch_references("malaria first line")
        self.assertIn("FETCHES_REFERENCES=False", str(ctx.exception))

    def test_paraphrase_refuses(self):
        src = _sources()[0]
        with self.assertRaises(groundcite.CiteRefusal) as ctx:
            groundcite.paraphrase_passage(src, 0, 10)
        self.assertIn("EVIDENCE_PARAPHRASED=False", str(ctx.exception))

    def test_trust_score_refuses(self):
        with self.assertRaises(groundcite.CiteRefusal) as ctx:
            groundcite.trust_score({"claims": []})
        self.assertIn("GENERATES_CONFIDENCE=False", str(ctx.exception))


class TestCensus(unittest.TestCase):
    def test_census_shape(self):
        c = groundcite.census()
        self.assertEqual(c["adapter"], "stdlib-exact")
        self.assertEqual(c["adopters"], ["packages/medgemma"])
        self.assertEqual(c["adopter_count"], 1)
        self.assertTrue(c["adopted_from_birth"])
        self.assertFalse(c["posture"]["fetches_references"])
        self.assertFalse(c["posture"]["generates_confidence"])


if __name__ == "__main__":
    unittest.main()
