"""Tests for channelgate — channel-parity rail (ADR-0155)."""

import unittest

import channelgate


class TestRegistry(unittest.TestCase):
    def test_get_channel(self):
        ch = channelgate.get_channel("ussd")
        self.assertEqual(sorted(ch["capabilities"]),
                         ["consent-proof", "refusal-grammar"])

    def test_unknown_refuses_named(self):
        with self.assertRaises(channelgate.ChannelError) as ctx:
            channelgate.get_channel("smoke-signals")
        self.assertIn("smoke-signals", str(ctx.exception))

    def test_all_ratified_four_eyes(self):
        for c in channelgate.PARITY:
            self.assertEqual(
                len(channelgate.get_channel(c)["ratified_by"]),
                2)


class TestParity(unittest.TestCase):
    def test_parity_computed(self):
        rep = channelgate.parity_report()
        self.assertEqual(rep["channels"]["pwa"]["status"], "FULL")
        self.assertEqual(rep["channels"]["ussd"]["status"],
                         "GAPPED")

    def test_gaps_named(self):
        rep = channelgate.parity_report()
        self.assertEqual(
            rep["gap_names"]["ussd"],
            ["identity-proof", "offline-queue", "rich-media"])
        self.assertEqual(rep["gap_names"]["whatsapp"],
                         ["offline-queue"])
        self.assertEqual(rep["gap_names"]["voice"],
                         ["offline-queue", "rich-media"])

    def test_gapped_channels_named(self):
        rep = channelgate.parity_report()
        self.assertEqual(rep["gapped_channels"],
                         ["ussd", "voice", "whatsapp"])


class TestAssertCapability(unittest.TestCase):
    def test_held(self):
        res = channelgate.assert_capability("ussd",
                                            "refusal-grammar")
        self.assertEqual(res["status"], "HELD")

    def test_unheld_refuses_named(self):
        with self.assertRaises(channelgate.ChannelError) as ctx:
            channelgate.assert_capability("ussd", "rich-media")
        msg = str(ctx.exception)
        self.assertIn("ussd", msg)
        self.assertIn("rich-media", msg)

    def test_undeclared_capability_refuses(self):
        with self.assertRaises(channelgate.ChannelError) as ctx:
            channelgate.assert_capability("pwa", "telepathy")
        self.assertIn("telepathy", str(ctx.exception))

    def test_census(self):
        c = channelgate.census()
        self.assertFalse(any(c["posture"].values()))
        self.assertEqual(c["channel_count"], 4)
        self.assertEqual(c["capability_count"], 5)


if __name__ == "__main__":
    unittest.main()
