"""Determinism and contract tests for the hl7proof demo (ADR-0099)."""

from __future__ import annotations

import hashlib
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))

import demo_hl7port  # noqa: E402

SEVERITIES = ["green", "green", "green", "green",
              "green", "green", "green", "green"]


class TestDeterminism(unittest.TestCase):
    def test_two_runs_same_bytes(self):
        a = json.dumps(demo_hl7port.run_demo(), sort_keys=True,
                       separators=(",", ":"))
        b = json.dumps(demo_hl7port.run_demo(), sort_keys=True,
                       separators=(",", ":"))
        self.assertEqual(a, b)

    def test_clock_and_version_pinned(self):
        body = demo_hl7port.run_demo()
        self.assertEqual(body["generated_at"], "2026-12-05T00:00:00Z")
        self.assertEqual(body["demo"], "hl7proof-demo@1.0.0")

    def test_truth_pins_match_payload(self):
        body = demo_hl7port.run_demo()
        self.assertEqual([d["name"] for d in body["drills"]],
                         demo_hl7port.TRUTH["drill_names"])
        self.assertEqual([d["severity"] for d in body["drills"]],
                         demo_hl7port.TRUTH["severities"])
        self.assertEqual(demo_hl7port.TRUTH["severities"], SEVERITIES)


class TestStampContract(unittest.TestCase):
    def test_sha_over_compact_body(self):
        body = demo_hl7port.run_demo()
        sha = body.pop("sha256")
        expect = hashlib.sha256(json.dumps(
            body, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        self.assertEqual(sha, expect)
        self.assertEqual(body["self_integrity"], {"contract": "compact"})


class TestPayloadShape(unittest.TestCase):
    def test_eight_drills_exact_severities(self):
        body = demo_hl7port.run_demo()
        self.assertEqual(len(body["drills"]), 8)
        self.assertEqual([d["severity"] for d in body["drills"]],
                         SEVERITIES)

    def test_fields_drill_green(self):
        body = demo_hl7port.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "fields-pass-deterministic")
        self.assertEqual(drill["verdict"], "pass")
        self.assertEqual(drill["rows"], 7)
        self.assertTrue(drill["digests_match"])
        self.assertEqual(drill["message_type"], "ADT^A01")

    def test_violations_all_named(self):
        body = demo_hl7port.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "violations-named-row-column-rule")
        self.assertEqual(drill["verdict"], "fail")
        self.assertEqual(drill["violation_count"], 2)
        self.assertTrue(drill["all_named"])
        self.assertTrue(drill["absence_named"])
        self.assertEqual(drill["empty_fields"], ["PID-5", "PV1-2"])

    def test_framing_drill_green(self):
        body = demo_hl7port.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "framing-refused-never-unwrapped")
        self.assertTrue(drill["mllp_refused"])
        self.assertTrue(drill["batch_refused_names_segment"])
        self.assertTrue(drill["bare_lf_refused"])
        self.assertTrue(drill["xml_refused"])
        self.assertTrue(drill["noise_refused"])

    def test_message_type_drill_green(self):
        body = demo_hl7port.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "message-type-declared-never-sniffed")
        self.assertTrue(drill["unknown_refused_names_type"])
        self.assertTrue(drill["unknown_names_candidates"])
        self.assertTrue(drill["empty_msh9_refused"])
        self.assertTrue(drill["pinned_passes_stated"])
        self.assertEqual(drill["message_type_selection"],
                         "declared in MSH-9, never sniffed")

    def test_components_drill_green(self):
        body = demo_hl7port.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "components-never-exploded")
        self.assertEqual(drill["obr_4_verbatim"], ["883-9^HbA1c^LN"])
        self.assertEqual(drill["pid_3_verbatim"],
                         ["OH-0042917^^^OH^MR"])
        self.assertFalse(drill["components_exploded"])

    def test_repetitions_drill_green(self):
        body = demo_hl7port.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "repetitions-legal-wire-order")
        self.assertEqual(drill["verdict"], "pass")
        self.assertEqual(drill["rows"], 12)
        self.assertEqual(drill["obx_5_wire_order"],
                         ["5.9", "13.2", "5.9"])
        self.assertEqual(drill["repetitions"], 4)

    def test_absence_drill_green(self):
        body = demo_hl7port.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "absence-is-not-a-value")
        self.assertEqual(drill["absent_fields"], ["PID-5"])
        self.assertTrue(drill["absence_named_in_source"])
        self.assertTrue(drill["absence_named_in_violations"])
        self.assertTrue(drill["segment_absence_refused"])
        self.assertEqual(drill["verdict"], "fail")

    def test_adoption_census_ten_sites_green(self):
        body = demo_hl7port.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "adoption-census-ten-sites")
        self.assertEqual(drill["severity"], "green")
        self.assertEqual(drill["sites_count"], 10)
        self.assertEqual(drill["adopted_count"], 10)
        self.assertTrue(drill["hl7port_named"])
        self.assertTrue(drill["all_adopted"])
        self.assertIn("ADR-0099", drill["remainder"])

    def test_registry_scope_counts_pinned(self):
        body = demo_hl7port.run_demo()
        self.assertEqual(body["registry_scope"]["entries"], 10)
        self.assertEqual(body["registry_scope"]["kinds"], 10)
        self.assertTrue(body["registry_scope"]["fail_closed"])

    def test_adapter_bridge_census_in_payload(self):
        body = demo_hl7port.run_demo()
        bridge = body["adapter"]["bridge"]
        self.assertEqual(bridge["adapter"], "stdlib-cleanroom")
        self.assertIn("hl7", bridge["refused_dependency"])
        self.assertFalse(bridge["components_exploded"])
        self.assertFalse(bridge["mllp_unwrapped"])
        self.assertFalse(bridge["batches_split"])
        self.assertEqual(body["mechanism"]["name"],
                         "hl7port-cleanroom-bridge")

    def test_doctrine_lines_pinned(self):
        body = demo_hl7port.run_demo()
        self.assertEqual(len(body["doctrine"]), 6)
        joined = " ".join(body["doctrine"])
        self.assertIn("dependency purity", joined)
        self.assertIn("components are never exploded", joined)
        self.assertIn("repetitions are legal data", joined)
        self.assertIn("absence is not a value", joined)
        self.assertIn("10 sites", joined)


class TestFileEmission(unittest.TestCase):
    def test_payload_written_deterministic(self):
        body = demo_hl7port.run_demo()
        expect = json.dumps(body, sort_keys=True, separators=(",", ":"))
        if os.path.exists(demo_hl7port.OUT):
            with open(demo_hl7port.OUT) as fh:
                self.assertEqual(fh.read(), expect)


if __name__ == "__main__":
    unittest.main()
