"""mcpgate tests (ADR-0145)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

import mcpgate  # noqa: E402


class TestTools(unittest.TestCase):
    def test_closed_four_eyes_read_only(self):
        for t in mcpgate.TOOLS:
            tool = mcpgate.get_tool(t)
            self.assertGreaterEqual(len(tool["ratified_by"]), 2)
            self.assertFalse(tool["writes"])

    def test_unknown_refuses(self):
        with self.assertRaises(mcpgate.McpGateError) as ctx:
            mcpgate.get_tool("pji-vibes")
        self.assertIn("candidates", str(ctx.exception))

    def test_unratified_refuses(self):
        ghost = {"t": {"description": "d", "input_keys": (),
                       "writes": False, "ratified_by": ("one",)}}
        with self.assertRaises(mcpgate.McpGateError):
            mcpgate.get_tool("t", ghost)

    def test_writes_refuse(self):
        ghost = {"t": {"description": "d", "input_keys": (),
                       "writes": True,
                       "ratified_by": ("a", "b")}}
        with self.assertRaises(mcpgate.McpGateError) as ctx:
            mcpgate.get_tool("t", ghost)
        self.assertIn("read-only", str(ctx.exception))


class TestDescriptors(unittest.TestCase):
    def test_deterministic(self):
        a = mcpgate.descriptors()
        b = mcpgate.descriptors()
        self.assertEqual(a["registry_digest"], b["registry_digest"])
        self.assertEqual(a["tool_count"], 3)
        self.assertTrue(a["all_read_only"])

    def test_names_sorted(self):
        names = [t["name"] for t in
                 mcpgate.descriptors()["tools"]]
        self.assertEqual(names, sorted(mcpgate.TOOLS))


class TestVerify(unittest.TestCase):
    def test_drift_refuses_named(self):
        with self.assertRaises(mcpgate.McpGateError) as ctx:
            mcpgate.verify_descriptor(
                "pji-cohort-run",
                {"input_keys": ("definition",), "writes": False})
        self.assertIn("input_keys", str(ctx.exception))

    def test_writes_drift_refuses(self):
        with self.assertRaises(mcpgate.McpGateError):
            mcpgate.verify_descriptor(
                "pji-cohort-run",
                {"input_keys": ("definition", "members"),
                 "writes": True})

    def test_verified(self):
        v = mcpgate.verify_descriptor(
            "pji-cohort-run",
            {"input_keys": ("definition", "members"),
             "writes": False})
        self.assertEqual(v["status"], "VERIFIED")


class TestCensus(unittest.TestCase):
    def test_posture_and_census(self):
        self.assertFalse(any(mcpgate.POSTURE.values()))
        c = mcpgate.census()
        self.assertEqual(c["package"], "mcpgate")
        self.assertEqual(c["tool_count"], 3)
        self.assertEqual(c["adopter_count"], 1)


if __name__ == "__main__":
    unittest.main()
