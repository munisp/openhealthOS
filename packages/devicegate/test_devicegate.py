"""Unit tests for devicegate (ADR-0109)."""
import unittest

import devicegate
from devicegate import (
    DeviceRefusal,
    register_device, capability_floor, assert_tier_allowed,
    assert_fallback, report_device_claim, cite_device_claim_as_fact,
    device_report, census,
)


def _registry():
    reg = {}
    register_device(reg, "edge-tablet-12gb", ram_gb=12,
                    free_storage_gb=32, accelerator=False,
                    probed_by="dr-amina", witnessed_by="dr-bello",
                    probed_at="2026-12-06T00:00:00Z")
    return reg


class TestRegistration(unittest.TestCase):
    def test_register_ok(self):
        reg = _registry()
        self.assertEqual(reg["edge-tablet-12gb"]["ram_gb"], 12)
        self.assertEqual(reg["edge-tablet-12gb"]["witnessed_by"],
                         "dr-bello")

    def test_empty_id_refuses(self):
        with self.assertRaises(DeviceRefusal):
            register_device({}, "  ", ram_gb=12, free_storage_gb=32,
                            accelerator=False, probed_by="a",
                            witnessed_by="b", probed_at="t")

    def test_zero_ram_refuses(self):
        with self.assertRaises(DeviceRefusal):
            register_device({}, "d1", ram_gb=0, free_storage_gb=32,
                            accelerator=False, probed_by="a",
                            witnessed_by="b", probed_at="t")

    def test_bool_ram_refuses(self):
        with self.assertRaises(DeviceRefusal):
            register_device({}, "d1", ram_gb=True, free_storage_gb=32,
                            accelerator=False, probed_by="a",
                            witnessed_by="b", probed_at="t")

    def test_negative_storage_refuses(self):
        with self.assertRaises(DeviceRefusal):
            register_device({}, "d1", ram_gb=12, free_storage_gb=-1,
                            accelerator=False, probed_by="a",
                            witnessed_by="b", probed_at="t")

    def test_non_bool_accelerator_refuses(self):
        with self.assertRaises(DeviceRefusal):
            register_device({}, "d1", ram_gb=12, free_storage_gb=32,
                            accelerator="yes", probed_by="a",
                            witnessed_by="b", probed_at="t")

    def test_empty_prober_refuses(self):
        with self.assertRaises(DeviceRefusal):
            register_device({}, "d1", ram_gb=12, free_storage_gb=32,
                            accelerator=False, probed_by="",
                            witnessed_by="b", probed_at="t")

    def test_empty_witness_refuses(self):
        with self.assertRaises(DeviceRefusal):
            register_device({}, "d1", ram_gb=12, free_storage_gb=32,
                            accelerator=False, probed_by="a",
                            witnessed_by=" ", probed_at="t")

    def test_self_witnessed_refuses(self):
        with self.assertRaises(DeviceRefusal) as ctx:
            register_device({}, "d1", ram_gb=12, free_storage_gb=32,
                            accelerator=False, probed_by="a",
                            witnessed_by="a", probed_at="t")
        self.assertIn("four-eyes", str(ctx.exception))

    def test_empty_timestamp_refuses(self):
        with self.assertRaises(DeviceRefusal):
            register_device({}, "d1", ram_gb=12, free_storage_gb=32,
                            accelerator=False, probed_by="a",
                            witnessed_by="b", probed_at="")

    def test_duplicate_refuses(self):
        reg = _registry()
        with self.assertRaises(DeviceRefusal) as ctx:
            register_device(reg, "edge-tablet-12gb", ram_gb=12,
                            free_storage_gb=32, accelerator=False,
                            probed_by="a", witnessed_by="b",
                            probed_at="t")
        self.assertIn("edge-tablet-12gb", str(ctx.exception))


class TestCapabilityFloor(unittest.TestCase):
    def test_mobile_floor(self):
        floor = capability_floor("mobile-4b")
        self.assertEqual(floor["min_ram_gb"], 12)
        self.assertFalse(floor["accelerator_required"])

    def test_hub_floor(self):
        floor = capability_floor("hub-27b")
        self.assertTrue(floor["accelerator_required"])

    def test_unknown_tier_refuses_naming_candidates(self):
        with self.assertRaises(DeviceRefusal) as ctx:
            capability_floor("mobile-2b")
        self.assertIn("mobile-4b", str(ctx.exception))


class TestTierAdmission(unittest.TestCase):
    def test_admitted_with_headroom(self):
        admission = assert_tier_allowed(_registry(), "edge-tablet-12gb",
                                        "mobile-4b")
        self.assertTrue(admission["admitted"])
        self.assertEqual(admission["headroom_ram_gb"], 0)
        self.assertEqual(admission["headroom_storage_gb"], 24)

    def test_unprofiled_device_refuses_naming_candidates(self):
        with self.assertRaises(DeviceRefusal) as ctx:
            assert_tier_allowed(_registry(), "mystery-phone",
                                "mobile-4b")
        self.assertIn("edge-tablet-12gb", str(ctx.exception))

    def test_below_ram_floor_refuses_naming_shortfall(self):
        reg = _registry()
        register_device(reg, "ward-phone-8gb", ram_gb=8,
                        free_storage_gb=32, accelerator=False,
                        probed_by="dr-amina", witnessed_by="dr-bello",
                        probed_at="t")
        with self.assertRaises(DeviceRefusal) as ctx:
            assert_tier_allowed(reg, "ward-phone-8gb", "mobile-4b")
        self.assertIn("8GB < floor 12GB", str(ctx.exception))

    def test_below_storage_floor_refuses(self):
        reg = _registry()
        register_device(reg, "tight-tablet", ram_gb=16,
                        free_storage_gb=4, accelerator=False,
                        probed_by="dr-amina", witnessed_by="dr-bello",
                        probed_at="t")
        with self.assertRaises(DeviceRefusal) as ctx:
            assert_tier_allowed(reg, "tight-tablet", "mobile-4b")
        self.assertIn("free storage 4GB < floor 8GB",
                      str(ctx.exception))

    def test_hub_without_accelerator_refuses(self):
        with self.assertRaises(DeviceRefusal) as ctx:
            assert_tier_allowed(_registry(), "edge-tablet-12gb",
                                "hub-27b")
        self.assertIn("RAM 12GB < floor 64GB", str(ctx.exception))

    def test_unknown_tier_refuses_before_device_lookup(self):
        with self.assertRaises(DeviceRefusal):
            assert_tier_allowed(_registry(), "edge-tablet-12gb",
                                "mobile-2b")

    def test_hub_admitted_on_hub_hardware(self):
        reg = _registry()
        register_device(reg, "facility-hub", ram_gb=128,
                        free_storage_gb=500, accelerator=True,
                        probed_by="dr-amina", witnessed_by="dr-bello",
                        probed_at="t")
        admission = assert_tier_allowed(reg, "facility-hub", "hub-27b")
        self.assertTrue(admission["admitted"])


class TestFallback(unittest.TestCase):
    def test_refuse_ok(self):
        self.assertEqual(assert_fallback("refuse")["fallback"],
                         "refuse")

    def test_retained_tier_ok(self):
        self.assertEqual(
            assert_fallback("retained-tier")["fallback"],
            "retained-tier")

    def test_cloud_refuses(self):
        with self.assertRaises(DeviceRefusal) as ctx:
            assert_fallback("cloud")
        self.assertIn("PHI", str(ctx.exception))

    def test_unknown_fallback_refuses(self):
        with self.assertRaises(DeviceRefusal) as ctx:
            assert_fallback("wifi-when-nearby")
        self.assertIn("refuse", str(ctx.exception))


class TestDeviceClaims(unittest.TestCase):
    def test_report_claim(self):
        claim = report_device_claim("e4b-12gb-fit")
        self.assertEqual(claim["status"], "vendor-claim-unverified")

    def test_unknown_claim_refuses(self):
        with self.assertRaises(DeviceRefusal):
            report_device_claim("e4b-runs-on-2gb")

    def test_cite_as_fact_refuses(self):
        with self.assertRaises(DeviceRefusal) as ctx:
            cite_device_claim_as_fact("e4b-thermal")
        self.assertIn("spec sheet is not a benchmark",
                      str(ctx.exception))


class TestDeviceReport(unittest.TestCase):
    def test_report_computes(self):
        report = device_report(_registry(), "edge-tablet-12gb",
                               "mobile-4b")
        self.assertTrue(report["admitted"])
        self.assertEqual(report["floor"]["min_ram_gb"], 12)
        self.assertEqual(report["probed_by"], "dr-amina")
        self.assertEqual(report["fallback"]["fallback"], "refuse")

    def test_report_refuses_below_floor(self):
        reg = _registry()
        register_device(reg, "ward-phone-8gb", ram_gb=8,
                        free_storage_gb=32, accelerator=False,
                        probed_by="dr-amina", witnessed_by="dr-bello",
                        probed_at="t")
        with self.assertRaises(DeviceRefusal):
            device_report(reg, "ward-phone-8gb", "mobile-4b")


class TestCensus(unittest.TestCase):
    def test_posture_all_false(self):
        posture = census()["posture"]
        self.assertEqual(len(posture), 6)
        self.assertFalse(any(posture.values()))

    def test_floors_in_census(self):
        floors = census()["tier_floors"]
        self.assertEqual(sorted(floors), ["hub-27b", "mobile-4b"])

    def test_adopters_stated(self):
        c = census()
        self.assertEqual(c["adopters"], ["packages/medgemma"])
        self.assertIn("wave 45", c["adopted_from_birth"])
        self.assertIn("census scope stated", c["adoption_scope"])


if __name__ == "__main__":
    unittest.main()
