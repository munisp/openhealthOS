"""Tests for audiogate — audio & burned-in-text PHI redaction
rail (ADR-0131)."""

import unittest

import audiogate
from audiogate import AudioError


VOICE_CANDIDATES = [
    {"cls": "person-name", "start_s": 1.0, "end_s": 2.5},
    {"cls": "phone-number", "start_s": 5.0, "end_s": 8.0},
    {"cls": "location", "start_s": 30.0, "end_s": 31.5},
]

RECT_CANDIDATES = [
    {"cls": "person-name", "page": 1, "x": 120, "y": 80,
     "w": 600, "h": 60},
    {"cls": "date-of-birth", "page": 1, "x": 120, "y": 160,
     "w": 400, "h": 60},
]


class TestRegistry(unittest.TestCase):
    def test_profiles_are_closed_data(self):
        self.assertEqual(sorted(audiogate.MEDIA_PROFILES),
                         ["clinic-voice-note",
                          "consultation-recording",
                          "scan-referral-letter"])

    def test_span_classes_are_closed(self):
        self.assertEqual(sorted(audiogate.SPAN_CLASSES),
                         ["date-of-birth", "facility-name",
                          "location", "person-name",
                          "phone-number"])

    def test_unknown_profile_refuses_naming_candidates(self):
        with self.assertRaises(AudioError) as ctx:
            audiogate.get_profile("random-mp3")
        self.assertIn("clinic-voice-note", str(ctx.exception))

    def test_bool_and_prose_refuse(self):
        for bad in (True, "", "   "):
            with self.assertRaises(AudioError):
                audiogate.get_profile(bad)

    def test_unratified_refuses_four_eyes(self):
        reg = {"x": {"name": "x", "kind": "audio",
                     "duration_s": 10, "ratified_by": ("one",)}}
        with self.assertRaises(AudioError) as ctx:
            audiogate.get_profile("x", registry=reg)
        self.assertIn("four eyes", str(ctx.exception))


class TestPropose(unittest.TestCase):
    def test_proposal_is_draft_never_applies(self):
        p = audiogate.propose_spans("clinic-voice-note",
                                    VOICE_CANDIDATES)
        self.assertEqual(p["status"], "DRAFT")
        self.assertIs(p["applied"], False)
        self.assertEqual(p["proposed_count"], 3)
        self.assertEqual(p["kind"], "audio")

    def test_unknown_class_refuses_naming_candidates(self):
        bad = [{"cls": "hiv-status", "start_s": 1.0,
                "end_s": 2.0}]
        with self.assertRaises(AudioError) as ctx:
            audiogate.propose_spans("clinic-voice-note", bad)
        self.assertIn("hiv-status", str(ctx.exception))
        self.assertIn("person-name", str(ctx.exception))

    def test_out_of_bounds_span_refuses_naming_bounds(self):
        bad = [{"cls": "person-name", "start_s": 40.0,
                "end_s": 45.0}]
        with self.assertRaises(AudioError) as ctx:
            audiogate.propose_spans("clinic-voice-note", bad)
        self.assertIn("42", str(ctx.exception))

    def test_rect_on_audio_mixes_provenance_refuses(self):
        with self.assertRaises(AudioError) as ctx:
            audiogate.propose_spans("clinic-voice-note",
                                    RECT_CANDIDATES)
        self.assertIn("mixes", str(ctx.exception))

    def test_time_span_on_burned_in_mixes_provenance_refuses(self):
        with self.assertRaises(AudioError) as ctx:
            audiogate.propose_spans("scan-referral-letter",
                                    VOICE_CANDIDATES)
        self.assertIn("mixes", str(ctx.exception))

    def test_rect_span_validates(self):
        p = audiogate.propose_spans("scan-referral-letter",
                                    RECT_CANDIDATES)
        self.assertEqual(p["proposed_count"], 2)
        self.assertEqual(p["kind"], "burned-in-text")

    def test_empty_candidates_is_absence(self):
        with self.assertRaises(AudioError):
            audiogate.propose_spans("clinic-voice-note", [])

    def test_prose_candidates_refuse(self):
        with self.assertRaises(AudioError):
            audiogate.propose_spans("clinic-voice-note",
                                    "the transcript")


class TestRatify(unittest.TestCase):
    def _proposal(self):
        return audiogate.propose_spans("clinic-voice-note",
                                       VOICE_CANDIDATES)

    def test_unapproved_named(self):
        r = audiogate.ratify_spans(self._proposal(),
                                   approved_indices=[0, 2],
                                   by="aud-sade")
        self.assertEqual(r["unapproved"], [1])
        self.assertEqual(r["approved"], [0, 2])
        self.assertEqual(r["ratified_by"], "aud-sade")

    def test_approval_of_unobserved_index_refuses(self):
        with self.assertRaises(AudioError) as ctx:
            audiogate.ratify_spans(self._proposal(),
                                   approved_indices=[7],
                                   by="aud-sade")
        self.assertIn("7", str(ctx.exception))

    def test_prose_indices_refuse(self):
        with self.assertRaises(AudioError):
            audiogate.ratify_spans(self._proposal(),
                                   approved_indices="all",
                                   by="aud-sade")

    def test_unnamed_human_refuses(self):
        with self.assertRaises(AudioError):
            audiogate.ratify_spans(self._proposal(),
                                   approved_indices=[0], by="")

    def test_draft_required(self):
        with self.assertRaises(AudioError):
            audiogate.ratify_spans({"status": "APPLIED"},
                                   approved_indices=[], by="a")


class TestRedact(unittest.TestCase):
    def _ratified(self, indices, candidates=VOICE_CANDIDATES,
                  media="clinic-voice-note"):
        p = audiogate.propose_spans(media, candidates)
        return audiogate.ratify_spans(p, approved_indices=indices,
                                      by="aud-sade")

    def test_redact_with_unapproved_refuses_naming_them(self):
        r = self._ratified([0])
        with self.assertRaises(AudioError) as ctx:
            audiogate.redact(r)
        msg = str(ctx.exception)
        self.assertIn("UNAPPROVED", msg)
        self.assertIn("[1, 2]", msg)

    def test_redact_mutes_only_approved(self):
        r = self._ratified([0, 1, 2])
        out = audiogate.redact(r)
        self.assertEqual(out["redacted_s"], 6.0)
        self.assertEqual([m["cls"] for m in out["muted"]],
                         ["person-name", "phone-number",
                          "location"])
        self.assertIn("residual", out)

    def test_burned_in_blocks_rects(self):
        r = self._ratified([0, 1], RECT_CANDIDATES,
                           "scan-referral-letter")
        out = audiogate.redact(r)
        self.assertEqual(out["blocked_count"], 2)
        self.assertEqual(out["blocked"][0]["cls"], "person-name")

    def test_draft_set_refuses_to_redact(self):
        p = audiogate.propose_spans("clinic-voice-note",
                                    VOICE_CANDIDATES)
        with self.assertRaises(AudioError):
            audiogate.redact(p)

    def test_verdict_names_unapproved_never_claims_clean(self):
        bad = self._ratified([0])
        v = audiogate.redaction_verdict(bad)
        self.assertIs(v["releasable"], False)
        self.assertEqual(v["unapproved_named"], [1, 2])
        good = self._ratified([0, 1, 2])
        v2 = audiogate.redaction_verdict(good)
        self.assertIs(v2["releasable"], True)
        self.assertIn("never claims clean", v2["note"])


class TestFourEyes(unittest.TestCase):
    def test_self_audit_refuses(self):
        with self.assertRaises(AudioError) as ctx:
            audiogate.verify_redaction(
                "clinic-voice-note", VOICE_CANDIDATES,
                approved_indices=[0], reporter="aud-sade",
                auditor="aud-sade")
        self.assertIn("four eyes", str(ctx.exception))

    def test_overridden_always_false(self):
        v = audiogate.verify_redaction(
            "clinic-voice-note", VOICE_CANDIDATES,
            approved_indices=[0, 1, 2], reporter="aud-sade",
            auditor="aud-tunde")
        self.assertIs(v["overridden"], False)


class TestCensus(unittest.TestCase):
    def test_census_shape(self):
        c = audiogate.census()
        self.assertEqual(c["version"], "1.0.0")
        self.assertEqual(c["profile_count"], 3)
        self.assertEqual(c["span_class_count"], 5)
        self.assertEqual(len(c["posture"]), 7)
        self.assertTrue(all(v is False
                            for v in c["posture"].values()))
        self.assertEqual(c["adopters"], ["packages/docclean"])
        self.assertEqual(c["adopted_from_birth"],
                         "wave 67 (ADR-0131)")


if __name__ == "__main__":
    unittest.main()
