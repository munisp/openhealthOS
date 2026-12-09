import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))

import adaptgate  # noqa: E402
from adaptgate import AdaptgateError  # noqa: E402


class TestRegistry(unittest.TestCase):
    def test_registry_is_closed_data(self):
        self.assertEqual(sorted(adaptgate.REGISTRY),
                         ["medgemma", "medsiglip", "mjepa"])
        self.assertEqual(adaptgate.__version__, "1.0.0")
        self.assertEqual(adaptgate.ADAPTER, "stdlib-canned")
        self.assertEqual(adaptgate.ADAPTER_LIVE, "adaptgate-live")

    def test_unknown_adapter_refuses(self):
        with self.assertRaises(AdaptgateError) as ctx:
            adaptgate.get_entry("ghost")
        self.assertIn("absence is not a value", str(ctx.exception))

    def test_versions_pinned(self):
        self.assertEqual(
            {k: adaptgate.REGISTRY[k]["version"]
             for k in sorted(adaptgate.REGISTRY)},
            {"medgemma": "2.3.0", "medsiglip": "1.0.0",
             "mjepa": "1.1.0"})

    def test_all_draft_only(self):
        self.assertTrue(all(e["draft_only"]
                            for e in adaptgate.REGISTRY.values()))

    def test_verify_registry_matches_estate(self):
        v = adaptgate.verify_registry()
        self.assertTrue(v["all_match"])
        self.assertEqual(v["adapter_count"], 3)
        self.assertFalse(v["weights_present_any"])
        self.assertEqual(v["scope"], adaptgate.REGISTRY_SCOPE)

    def test_verify_entry_pins(self):
        for name in ("medgemma", "medsiglip", "mjepa"):
            r = adaptgate.verify_entry(name)
            self.assertTrue(r["match"], r["mismatches"])
            self.assertEqual(r["mismatches"], [])
            self.assertFalse(r["weights_present"])

    def test_introspect_observes_declared_attributes(self):
        live = adaptgate.introspect("medsiglip")
        self.assertEqual(live["version"], "1.0.0")
        self.assertEqual(live["refused_dependencies"],
                         ["torch", "transformers"])
        self.assertEqual(live["posture_flags"],
                         {"generates": False, "trains_models": False,
                          "fine_tunes": False})

    def test_posture_refusals(self):
        self.assertFalse(adaptgate.GENERATES)
        self.assertFalse(adaptgate.TRAINS_MODELS)
        self.assertFalse(adaptgate.FINE_TUNES)
        self.assertIn("GENERATES=False", adaptgate.GENERATION_REFUSAL)
        self.assertIn("TRAINS_MODELS=False", adaptgate.TRAINING_REFUSAL)
        self.assertIn("FINE_TUNES=False", adaptgate.FINE_TUNE_REFUSAL)


class TestPCCP(unittest.TestCase):
    def test_change_classes_are_data(self):
        plan = adaptgate.list_change_classes()
        self.assertEqual(sorted(plan["allowed"]),
                         ["label-set-add", "modality-add",
                          "threshold-change", "tier-add",
                          "version-bump", "weights-refresh"])
        self.assertEqual(sorted(plan["prohibited"]),
                         ["confidence-emission", "diagnosis-output",
                          "findings-minting", "generation-surface",
                          "training-surface", "vendoring-weights",
                          "version-unpinning"])
        self.assertEqual(plan["allowed_count"], 6)
        self.assertEqual(plan["prohibited_count"], 7)
        self.assertEqual(plan["wave_bound"],
                         ["label-set-add", "modality-add", "tier-add",
                          "version-bump"])

    def test_allowed_change_returns_protocol(self):
        out = adaptgate.check_change("medgemma", "weights-refresh")
        self.assertTrue(out["allowed"])
        self.assertFalse(out["wave_bound"])
        self.assertTrue(any("sha256" in r for r in out["requires"]))
        self.assertTrue(any("four-eyes" in r for r in out["requires"]))

    def test_wave_bound_classes_flagged(self):
        for cls in ("label-set-add", "modality-add", "tier-add",
                    "version-bump"):
            out = adaptgate.check_change("mjepa", cls)
            self.assertTrue(out["wave_bound"])

    def test_threshold_change_keeps_threshold_as_data(self):
        out = adaptgate.check_change("medsiglip", "threshold-change")
        self.assertTrue(any("threshold remains data" in r
                            for r in out["requires"]))

    def test_prohibited_changes_refuse(self):
        for bad in ("confidence-emission", "diagnosis-output",
                    "findings-minting", "generation-surface",
                    "training-surface", "vendoring-weights",
                    "version-unpinning"):
            with self.assertRaises(AdaptgateError) as ctx:
                adaptgate.check_change("medgemma", bad)
            self.assertIn("refused", str(ctx.exception))

    def test_unknown_change_class_refuses(self):
        with self.assertRaises(AdaptgateError) as ctx:
            adaptgate.check_change("medgemma", "whatever")
        self.assertIn("absence is not a value", str(ctx.exception))

    def test_propose_returns_draft_never_applies(self):
        d = adaptgate.propose_change(
            "medsiglip", "threshold-change", rationale="re-measured",
            evidence="audit-pack-v2", approvers=["cmo", "lead"])
        self.assertEqual(d["status"], "draft-never-applies")
        self.assertEqual(d["approvers"], ["cmo", "lead"])
        self.assertIn("never", d["apply_refusal"])

    def test_propose_fail_closed(self):
        with self.assertRaises(AdaptgateError):
            adaptgate.propose_change("medsiglip", "threshold-change",
                                     rationale="", evidence="e",
                                     approvers=["a", "b"])
        with self.assertRaises(AdaptgateError):
            adaptgate.propose_change("medsiglip", "threshold-change",
                                     rationale="r", evidence="",
                                     approvers=["a", "b"])
        with self.assertRaises(AdaptgateError) as ctx:
            adaptgate.propose_change("medsiglip", "threshold-change",
                                     rationale="r", evidence="e",
                                     approvers=["solo"])
        self.assertIn("four-eyes", str(ctx.exception))
        with self.assertRaises(AdaptgateError):
            adaptgate.propose_change("medsiglip", "threshold-change",
                                     rationale="r", evidence="e",
                                     approvers=["a", "a"])

    def test_apply_change_refuses(self):
        with self.assertRaises(AdaptgateError) as ctx:
            adaptgate.apply_change("medsiglip", "threshold-change")
        self.assertEqual(str(ctx.exception), adaptgate.APPLY_REFUSAL)

    def test_pccp_status(self):
        s = adaptgate.pccp_status("mjepa")
        self.assertEqual(s["pccp_class"], "encoder")
        self.assertEqual(s["version"], "1.1.0")
        self.assertEqual(s["allowed_classes"], sorted(
            adaptgate.CHANGE_CLASSES))
        self.assertEqual(s["prohibited_classes"], sorted(
            adaptgate.PROHIBITED_CHANGES))


class TestCensus(unittest.TestCase):
    def test_census_shape(self):
        c = adaptgate.census()
        self.assertEqual(c["adapter_declared"], "stdlib-canned")
        self.assertEqual(c["entry_count"], 3)
        self.assertEqual(c["registry_entries"],
                         ["medgemma", "medsiglip", "mjepa"])
        self.assertEqual(c["versions"],
                         {"medgemma": "2.3.0", "medsiglip": "1.0.0",
                          "mjepa": "1.1.0"})
        self.assertEqual(c["licences"], ["HAI-DEF", "MIT"])
        self.assertTrue(c["all_draft_only"])
        self.assertTrue(c["verification"]["all_match"])
        self.assertFalse(c["weights_present_any"])
        self.assertEqual(c["posture"], {"generates": False,
                                        "trains_models": False,
                                        "fine_tunes": False})
        self.assertEqual(c["scope"], adaptgate.REGISTRY_SCOPE)

    def test_adoption_declared(self):
        c = adaptgate.census()
        self.assertEqual(c["adopters"], ["packages/aigov"])
        self.assertEqual(c["adopter_count"], 1)
        self.assertEqual(c["adopted_from_birth"], "wave 50 (ADR-0114)")
        self.assertIn("aigov@1.1.0", c["adoption_scope"])

    def test_scope_states_exclusion(self):
        self.assertIn("out of scope", adaptgate.REGISTRY_SCOPE)
        self.assertIn("medgemma", adaptgate.REGISTRY_SCOPE)


if __name__ == "__main__":
    unittest.main()
