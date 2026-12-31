"""Tests for journeygate — patient-journey intelligence rail
(ADR-0129)."""

import unittest

import journeygate
from journeygate import JourneyError


class TestRegistry(unittest.TestCase):
    def test_models_are_closed_data(self):
        self.assertEqual(sorted(journeygate.JOURNEY_MODELS),
                         ["anc-pregnancy", "hiv-cascade",
                          "tb-treatment"])

    def test_get_model_names_ratifiers(self):
        m = journeygate.get_model("anc-pregnancy")
        self.assertEqual(m["anchor"], "booking")
        self.assertEqual(len(m["ratified_by"]), 2)

    def test_unknown_model_refuses_naming_candidates(self):
        with self.assertRaises(JourneyError) as ctx:
            journeygate.get_model("obstetric")
        self.assertIn("anc-pregnancy", str(ctx.exception))

    def test_bool_and_prose_refuse(self):
        for bad in (True, "", "   "):
            with self.assertRaises(JourneyError):
                journeygate.get_model(bad)

    def test_unratified_refuses_four_eyes(self):
        reg = {"x": {"name": "x", "anchor": "a",
                     "milestones": ("a",), "expected_days": {"a": 0},
                     "ratified_by": ("only-one",)}}
        with self.assertRaises(JourneyError) as ctx:
            journeygate.get_model("x", registry=reg)
        self.assertIn("four eyes", str(ctx.exception))


class TestProposals(unittest.TestCase):
    def test_proposal_is_draft_never_applies(self):
        p = journeygate.propose_model(
            "cervical-screen", milestones=("screen", "treat"),
            expected_days={"screen": 0, "treat": 30},
            by="jny-sade")
        self.assertEqual(p["status"], "DRAFT")
        self.assertIs(p["applied"], False)
        self.assertNotIn("cervical-screen",
                         journeygate.JOURNEY_MODELS)

    def test_self_ratify_refuses(self):
        p = journeygate.propose_model(
            "cervical-screen", milestones=("screen",),
            expected_days={"screen": 0}, by="jny-sade")
        with self.assertRaises(JourneyError) as ctx:
            journeygate.ratify_model(p, by="jny-sade")
        self.assertIn("four eyes", str(ctx.exception))

    def test_ratify_never_mutates_registry(self):
        p = journeygate.propose_model(
            "cervical-screen", milestones=("screen",),
            expected_days={"screen": 0}, by="jny-sade")
        r = journeygate.ratify_model(p, by="jny-tunde")
        self.assertEqual(r["status"], "RATIFIED")
        self.assertNotIn("cervical-screen",
                         journeygate.JOURNEY_MODELS)


EVENTS = [{"milestone": "booking", "day": 10},
          {"milestone": "anc-1", "day": 12},
          {"milestone": "anc-4", "day": 140},
          {"milestone": "delivery", "day": 295}]


class TestTimeline(unittest.TestCase):
    def test_timeline_records_reached_and_missing(self):
        tl = journeygate.build_timeline(
            "PSE-ABC123", EVENTS, model="anc-pregnancy")
        self.assertEqual(tl["reached"],
                         ["booking", "anc-1", "anc-4", "delivery"])
        self.assertEqual(tl["missing"], ["pnc"])
        self.assertEqual(tl["span_days"], 285)

    def test_backward_clock_refuses_naming_delta(self):
        bad = [{"milestone": "booking", "day": 10},
               {"milestone": "anc-1", "day": 4}]
        with self.assertRaises(JourneyError) as ctx:
            journeygate.build_timeline("PSE-ABC123", bad,
                                       model="anc-pregnancy")
        msg = str(ctx.exception)
        self.assertIn("anc-1", msg)
        self.assertIn("6 days BEFORE", msg)

    def test_duplicate_milestone_refuses(self):
        dup = [{"milestone": "booking", "day": 1},
               {"milestone": "booking", "day": 2}]
        with self.assertRaises(JourneyError) as ctx:
            journeygate.build_timeline("PSE-ABC123", dup,
                                       model="anc-pregnancy")
        self.assertIn("booking", str(ctx.exception))

    def test_unknown_milestone_refuses_naming_candidates(self):
        bad = [{"milestone": "booking", "day": 1},
               {"milestone": "xray", "day": 2}]
        with self.assertRaises(JourneyError) as ctx:
            journeygate.build_timeline("PSE-ABC123", bad,
                                       model="anc-pregnancy")
        self.assertIn("anc-1", str(ctx.exception))

    def test_empty_events_is_absence(self):
        with self.assertRaises(JourneyError):
            journeygate.build_timeline("PSE-ABC123", [],
                                       model="anc-pregnancy")

    def test_prose_events_refuse(self):
        with self.assertRaises(JourneyError):
            journeygate.build_timeline("PSE-ABC123", "the notes",
                                       model="anc-pregnancy")


class TestAnalytics(unittest.TestCase):
    def test_variance_names_delta_days(self):
        a = journeygate.journey_analytics(
            "PSE-ABC123", EVENTS, model="anc-pregnancy")
        self.assertEqual(a["anchor_day"], 10)
        self.assertEqual(a["variance"]["delivery"]["delta_days"], 5)
        self.assertEqual(a["variance"]["anc-4"]["delta_days"], 10)

    def test_drop_off_is_named_never_hidden(self):
        a = journeygate.journey_analytics(
            "PSE-ABC123", EVENTS, model="anc-pregnancy")
        self.assertEqual(a["drop_off"], "pnc")
        self.assertIs(a["complete"], False)

    def test_complete_journey_states_absence(self):
        full = EVENTS + [{"milestone": "pnc", "day": 330}]
        a = journeygate.journey_analytics(
            "PSE-ABC123", full, model="anc-pregnancy")
        self.assertIs(a["drop_off"], None)
        self.assertIs(a["complete"], True)
        self.assertIn("complete", a["note"])


class TestCohortFloor(unittest.TestCase):
    def _journeys(self, n):
        return [{"patient_key": "PSE-%06d" % i,
                 "events": [{"milestone": "booking", "day": 0},
                            {"milestone": "anc-1", "day": 2}]}
                for i in range(n)]

    def test_below_floor_refuses(self):
        with self.assertRaises(JourneyError) as ctx:
            journeygate.cohort_journey_report(
                self._journeys(4), model="anc-pregnancy")
        self.assertIn("k-anonymity floor", str(ctx.exception))

    def test_at_floor_counts_only(self):
        rep = journeygate.cohort_journey_report(
            self._journeys(5), model="anc-pregnancy")
        self.assertEqual(rep["cohort_size"], 5)
        self.assertEqual(rep["drop_off_counts"], {"anc-4": 5})
        self.assertEqual(rep["completed"], 0)
        self.assertNotIn("patient_key", rep)


class TestFourEyes(unittest.TestCase):
    def test_self_audit_refuses(self):
        with self.assertRaises(JourneyError) as ctx:
            journeygate.verify_journey(
                "PSE-ABC123", EVENTS, model="anc-pregnancy",
                reporter="jny-sade", auditor="jny-sade")
        self.assertIn("four eyes", str(ctx.exception))

    def test_overridden_always_false(self):
        v = journeygate.verify_journey(
            "PSE-ABC123", EVENTS, model="anc-pregnancy",
            reporter="jny-sade", auditor="jny-tunde")
        self.assertIs(v["overridden"], False)
        self.assertEqual(v["drop_off"], "pnc")


class TestCensus(unittest.TestCase):
    def test_census_shape(self):
        c = journeygate.census()
        self.assertEqual(c["version"], "1.0.0")
        self.assertEqual(c["model_count"], 3)
        self.assertEqual(c["k_floor"], 5)
        self.assertEqual(len(c["posture"]), 7)
        self.assertTrue(all(v is False
                            for v in c["posture"].values()))
        self.assertEqual(c["adopters"], ["packages/panelcare"])
        self.assertEqual(c["adopted_from_birth"],
                         "wave 65 (ADR-0129)")


if __name__ == "__main__":
    unittest.main()
