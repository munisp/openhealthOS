"""Tests for vhchannel.channel_parity_report — channelgate
adoption (ADR-0155)."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))


class TestChannelParityReport(unittest.TestCase):
    def test_report_through_channelgate(self):
        import vhchannel
        rep = vhchannel.channel_parity_report()
        self.assertTrue(rep["engine"].startswith("channelgate:"))
        self.assertEqual(
            rep["parity"]["gap_names"]["ussd"],
            ["identity-proof", "offline-queue", "rich-media"])
        self.assertIn("rich-media", rep["refusal"])

    def test_report_is_draft(self):
        import vhchannel
        self.assertTrue(
            vhchannel.channel_parity_report()["draft"])


if __name__ == "__main__":
    unittest.main()
