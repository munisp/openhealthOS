"""Tests for the distgate rail (ADR-0150)."""

import unittest

import distgate

LEAN = {"apk_mb": 32, "cold_start_ms": 2900}
FAT = {"apk_mb": 55, "cold_start_ms": 5200}


class TestRegistry(unittest.TestCase):
    def test_channels_closed_four_eyes(self):
        ch = distgate.get_channel("direct-apk")
        self.assertIn("sideload", ch["name"].lower())
        with self.assertRaises(distgate.DistError) as ctx:
            distgate.get_channel("side-channel")
        self.assertIn("side-channel", str(ctx.exception))

    def test_floors_closed_four_eyes(self):
        fl = distgate.get_floor("low-end-android-10")
        self.assertEqual(fl["max_apk_mb"], 40)
        with self.assertRaises(distgate.DistError):
            distgate.get_floor(True)


class TestAssess(unittest.TestCase):
    def test_within_floor_passes(self):
        res = distgate.assess(LEAN, "direct-apk",
                              "low-end-android-10")
        self.assertEqual(res["verdict"], "WITHIN-FLOOR")
        self.assertNotIn("refusal", res)

    def test_breach_refuses_named(self):
        res = distgate.assess(FAT, "direct-apk",
                              "low-end-android-10")
        self.assertEqual(res["verdict"], "REFUSED")
        self.assertIn("apk_mb", res["refusal"])
        self.assertIn("cold_start_ms", res["refusal"])

    def test_missing_metric_refuses(self):
        with self.assertRaises(distgate.DistError) as ctx:
            distgate.assess({"apk_mb": 32}, "direct-apk",
                            "low-end-android-10")
        self.assertIn("cold_start_ms", str(ctx.exception))

    def test_bool_metric_refuses(self):
        with self.assertRaises(distgate.DistError):
            distgate.assess({"apk_mb": True,
                             "cold_start_ms": 100},
                            "direct-apk", "low-end-android-10")

    def test_assess_deterministic(self):
        a = distgate.assess(LEAN, "direct-apk",
                            "low-end-android-10")
        b = distgate.assess(dict(LEAN), "direct-apk",
                            "low-end-android-10")
        self.assertEqual(a, b)

    def test_mid_floor_admits_what_low_refuses(self):
        fat_mid = {"apk_mb": 55, "cold_start_ms": 2400}
        mid = distgate.assess(fat_mid, "play-store",
                              "mid-android-13")
        low = distgate.assess(fat_mid, "play-store",
                              "low-end-android-10")
        self.assertEqual(mid["verdict"], "WITHIN-FLOOR")
        self.assertEqual(low["verdict"], "REFUSED")

    def test_census(self):
        c = distgate.census()
        self.assertEqual(c["channel_count"], 3)
        self.assertEqual(c["floor_count"], 2)
        self.assertFalse(any(c["posture"].values()))


if __name__ == "__main__":
    unittest.main()
