"""Determinism and contract tests for the toolproof demo."""

from __future__ import annotations

import hashlib
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))

import demo_mcptools  # noqa: E402

SEVERITIES = ["green", "green", "green", "green", "green", "amber",
              "green", "green"]


class TestDemoDeterminism(unittest.TestCase):
    def test_two_runs_byte_identical(self):
        first = demo_mcptools.run_demo()
        second = demo_mcptools.run_demo()
        self.assertEqual(json.dumps(first, sort_keys=True),
                         json.dumps(second, sort_keys=True))
        self.assertEqual(first["sha256"], second["sha256"])

    def test_version_and_clock_pinned(self):
        body = demo_mcptools.run_demo()
        self.assertEqual(body["demo"], "toolproof-demo@1.0.0")
        self.assertEqual(body["generated_at"], "2026-12-06T00:00:00Z")


class TestStampContract(unittest.TestCase):
    def test_sha_over_compact_body(self):
        body = demo_mcptools.run_demo()
        sha = body.pop("sha256")
        expect = hashlib.sha256(json.dumps(
            body, sort_keys=True, separators=(",", ":"))
            .encode()).hexdigest()
        self.assertEqual(sha, expect)
        self.assertEqual(body["self_integrity"], {"contract": "compact"})


class TestDrillPins(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = demo_mcptools.run_demo()

    def test_eight_drills_exact_severities(self):
        self.assertEqual(len(self.body["drills"]), 8)
        self.assertEqual([d["severity"] for d in self.body["drills"]],
                         SEVERITIES)
        self.assertEqual([d["name"] for d in self.body["drills"]],
                         demo_mcptools.TRUTH["drill_names"])
        self.assertEqual(demo_mcptools.TRUTH["severities"], SEVERITIES)

    def test_read_drill(self):
        drill = self.body["drills"][0]
        self.assertEqual(drill["statuses"], ["ok", "ok"])
        self.assertEqual(drill["tools"],
                         ["fhir-patient-read", "bed-census-read"])

    def test_write_drill(self):
        drill = self.body["drills"][1]
        self.assertEqual(drill["status"], "pending")
        self.assertIn("people commit", drill["reason"])
        self.assertEqual(drill["write_fn_executions"], 0)
        self.assertTrue(drill["audit_verified"])

    def test_unknown_actor_drill(self):
        drill = self.body["drills"][2]
        self.assertEqual(drill["status"], "denied")
        self.assertIn("deny by default", drill["errors"][0])

    def test_unknown_tool_drill(self):
        drill = self.body["drills"][3]
        self.assertEqual(drill["status"], "denied")
        self.assertIn("unknown tool: delete-patient-record",
                      drill["errors"][0])

    def test_structured_errors_drill(self):
        drill = self.body["drills"][4]
        self.assertEqual(drill["status"], "error")
        self.assertIn("code", drill["errors"][0])
        self.assertIn("value", drill["errors"][0])

    def test_live_drill_stated_amber(self):
        drill = self.body["drills"][5]
        self.assertEqual(drill["severity"], "amber")
        self.assertIn("weights absent", drill["refusal"])
        self.assertFalse(drill["weights_present"])

    def test_adoption_drill_proves_real_wiring(self):
        drill = self.body["drills"][6]
        self.assertEqual(drill["severity"], "green")
        self.assertEqual(drill["task"], "tool-call-draft")
        self.assertEqual(drill["reads_served"], 2)
        self.assertEqual(drill["writes_pending"], 1)
        self.assertTrue(drill["audit_verified"])
        self.assertEqual(drill["gating_engine"],
                         "mcptools:mcptools@1.0.0")

    def test_census_drill(self):
        drill = self.body["drills"][7]
        self.assertEqual(drill["adapter"], "stdlib-exact")
        self.assertEqual(drill["risk_classes"], ["read", "write"])
        self.assertEqual(drill["adopters"], ["packages/medgemma"])
        self.assertEqual(drill["posture"],
                         {"unknown_tool_served": False,
                          "write_executes": False,
                          "unaudited_outcome": False,
                          "unlisted_actor_served": False})


class TestFileEmission(unittest.TestCase):
    def test_main_writes_payload(self):
        demo_mcptools.main()
        with open(demo_mcptools.OUT, encoding="utf-8") as fh:
            on_disk = json.load(fh)
        self.assertEqual(on_disk["demo"], "toolproof-demo@1.0.0")
        self.assertEqual(len(on_disk["drills"]), 8)


if __name__ == "__main__":
    unittest.main()
