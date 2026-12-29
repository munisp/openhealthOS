"""Tests for equipgate (ADR-0123)."""

import copy
import unittest

import equipgate

EVENTS = [{"day": 1, "actor": "bio-sade", "kind": "commissioned"},
          {"day": 40, "actor": "bio-tunde", "kind": "pm-service"}]


class TestRegistry(unittest.TestCase):
    def test_closed_three(self):
        self.assertEqual(sorted(equipgate.EQUIPMENT),
                         ["analyzer-cbc-3diff",
                          "cold-chain-fridge-tcw2000",
                          "oxygen-plant-psa-50"])

    def test_all_ratified(self):
        for entry in equipgate.EQUIPMENT.values():
            self.assertGreaterEqual(len(entry["ratified_by"]), 2)

    def test_unknown_refuses(self):
        with self.assertRaises(equipgate.EquipError):
            equipgate.get_model("ghost")

    def test_unratified_refuses(self):
        ghost = copy.deepcopy(equipgate.EQUIPMENT)
        ghost["ghost"] = {"name": "g", "oem": "x",
                          "serial_prefix": "G-", "serial_length": 5,
                          "uptime_sla_pct": 90.0,
                          "ratified_by": ("one",)}
        with self.assertRaises(equipgate.EquipError):
            equipgate.get_model("ghost", ghost)


class TestFourEyes(unittest.TestCase):
    def test_propose_draft_never_applies(self):
        reg = copy.deepcopy(equipgate.EQUIPMENT)
        draft = equipgate.propose_model(
            "autoclave-50l", {"name": "Autoclave", "oem": "x",
                              "serial_prefix": "ACL-", "serial_length": 10,
                              "uptime_sla_pct": 95.0},
            proposer="bio-sade", registry=reg)
        self.assertEqual(draft["status"], "DRAFT")
        self.assertNotIn("autoclave-50l", reg)

    def test_duplicate_refuses(self):
        reg = copy.deepcopy(equipgate.EQUIPMENT)
        with self.assertRaises(equipgate.EquipError):
            equipgate.propose_model(
                "oxygen-plant-psa-50",
                {"name": "x", "serial_prefix": "P-"},
                proposer="bio-sade", registry=reg)

    def test_no_prefix_refuses(self):
        with self.assertRaises(equipgate.EquipError):
            equipgate.propose_model("x", {"name": "x"},
                                    proposer="bio-sade")

    def test_self_ratify_refuses(self):
        draft = equipgate.propose_model(
            "x", {"name": "x", "serial_prefix": "X-"},
            proposer="bio-sade")
        with self.assertRaises(equipgate.EquipError):
            equipgate.ratify_model(draft, ratifier="bio-sade")

    def test_ratify_applies(self):
        reg = {}
        draft = equipgate.propose_model(
            "x", {"name": "x", "serial_prefix": "X-"},
            proposer="bio-sade", registry=reg)
        out = equipgate.ratify_model(draft, ratifier="bio-tunde",
                                     registry=reg)
        self.assertEqual(out["status"], "RATIFIED")
        self.assertEqual(len(reg["x"]["ratified_by"]), 2)


class TestSerial(unittest.TestCase):
    def test_good_serial(self):
        out = equipgate.check_serial("oxygen-plant-psa-50",
                                     "PSA50-000001")
        self.assertFalse(out["counterfeit"])

    def test_counterfeit_refuses_naming_candidates(self):
        with self.assertRaises(equipgate.EquipError):
            equipgate.check_serial("oxygen-plant-psa-50",
                                   "FAKE0-000001")

    def test_wrong_length_refuses(self):
        with self.assertRaises(equipgate.EquipError):
            equipgate.check_serial("oxygen-plant-psa-50", "PSA50-1")

    def test_bool_serial_refuses(self):
        with self.assertRaises(equipgate.EquipError):
            equipgate.check_serial("oxygen-plant-psa-50", True)


class TestHistory(unittest.TestCase):
    def test_seal_verify_roundtrip(self):
        chain = equipgate.seal_history("PSA50-000001", EVENTS)
        self.assertEqual(len(chain), 2)
        out = equipgate.verify_history(chain)
        self.assertTrue(out["intact"])

    def test_tampered_link_refuses_naming_index(self):
        chain = equipgate.seal_history("PSA50-000001", EVENTS)
        chain[1]["kind"] = "edited"
        with self.assertRaises(equipgate.EquipError) as ctx:
            equipgate.verify_history(chain)
        self.assertIn("link 1", str(ctx.exception))

    def test_empty_chain_refuses(self):
        with self.assertRaises(equipgate.EquipError):
            equipgate.verify_history([])

    def test_event_missing_field_refuses(self):
        with self.assertRaises(equipgate.EquipError):
            equipgate.seal_history("PSA50-000001",
                                   [{"day": 1, "kind": "x"}])

    def test_bool_day_refuses(self):
        with self.assertRaises(equipgate.EquipError):
            equipgate.seal_history("PSA50-000001",
                                   [{"day": True, "actor": "a",
                                     "kind": "x"}])


class TestUptime(unittest.TestCase):
    def test_within_sla(self):
        out = equipgate.compute_uptime("oxygen-plant-psa-50",
                                       down_hours=1.0,
                                       window_hours=720.0)
        self.assertTrue(out["within_sla"])
        self.assertFalse(out["escalated"])

    def test_breach_escalates_naming_delta(self):
        out = equipgate.compute_uptime("oxygen-plant-psa-50",
                                       down_hours=72.0,
                                       window_hours=720.0)
        self.assertTrue(out["escalated"])
        self.assertEqual(out["delta_pct"], 9.0)

    def test_down_exceeds_window_refuses(self):
        with self.assertRaises(equipgate.EquipError):
            equipgate.compute_uptime("oxygen-plant-psa-50",
                                     down_hours=800.0,
                                     window_hours=720.0)

    def test_zero_window_refuses(self):
        with self.assertRaises(equipgate.EquipError):
            equipgate.compute_uptime("oxygen-plant-psa-50",
                                     down_hours=0.0, window_hours=0)


class TestVerifyUptime(unittest.TestCase):
    def test_self_audit_refuses(self):
        with self.assertRaises(equipgate.EquipError):
            equipgate.verify_uptime("oxygen-plant-psa-50",
                                    down_hours=1.0, window_hours=720.0,
                                    reporter="bio-sade",
                                    auditor="bio-sade")

    def test_overridden_never(self):
        out = equipgate.verify_uptime("oxygen-plant-psa-50",
                                      down_hours=72.0,
                                      window_hours=720.0,
                                      reporter="bio-sade",
                                      auditor="bio-tunde")
        self.assertIs(out["overridden"], False)
        self.assertEqual(out["delta_pct"], 9.0)


class TestCensus(unittest.TestCase):
    def test_census_pins(self):
        c = equipgate.census()
        self.assertEqual(c["version"], "1.0.0")
        self.assertEqual(c["model_count"], 3)
        self.assertEqual(len(c["posture"]), 7)
        self.assertTrue(all(v is False for v in c["posture"].values()))
        self.assertEqual(c["adopters"], ["packages/cmms"])
        self.assertEqual(c["adopted_from_birth"], "wave 59 (ADR-0123)")


if __name__ == "__main__":
    unittest.main()
