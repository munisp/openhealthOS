"""Contract tests for medgemma (ADR-0091)."""

from __future__ import annotations

import hashlib
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "inferlock"))

import medgemma  # noqa: E402
from inferlock import (  # noqa: E402
    ArtifactRegistry,
    InferenceContract,
    InferlockError,
)

CLOCK = "2026-12-05T00:00:00Z"


def _registry():
    reg = ArtifactRegistry()
    medgemma.register_artifacts(reg)
    return reg


class TestAdapterDeclaration(unittest.TestCase):
    """The port declares its adapters honestly: live is production-only
    and injected; canned is the deterministic suite mode. There is no
    wheel to install — the license forbids vendoring the weights."""

    def test_adapter_constants(self):
        self.assertEqual(medgemma.ADAPTER_LIVE, "medgemma-live")
        self.assertEqual(medgemma.ADAPTER_CANNED, "stdlib-canned")
        self.assertEqual(medgemma.ADAPTER, medgemma.ADAPTER_CANNED)

    def test_seed_pinned(self):
        self.assertIsInstance(medgemma.SEED, int)
        self.assertEqual(medgemma.SEED, 20261205)


class TestLicencePosture(unittest.TestCase):
    """HAI-DEF is a custom licence with a use policy: weights can never
    be vendored or redistributed by this repository."""

    def test_vendored_pinned_false(self):
        self.assertEqual(medgemma.LICENCE["name"], "HAI-DEF")
        self.assertFalse(medgemma.LICENCE["vendored"])
        self.assertFalse(medgemma.LICENCE["redistribute"])
        self.assertEqual(medgemma.LICENCE["acceptance"],
                         "operator-download")

    def test_weights_absent_by_default(self):
        self.assertFalse(medgemma.weights_present())
        self.assertFalse(medgemma.weights_present(None))
        self.assertTrue(medgemma.weights_present({"m": "sha"}))

    def test_live_manifest_operator_pinned(self):
        self.assertEqual(len(medgemma.LIVE_MANIFEST), 4)
        for entry in medgemma.LIVE_MANIFEST:
            self.assertNotIn("sha256", entry)
            self.assertEqual(entry["licence_class"], "compose-only")
            self.assertIn(entry["tier"], medgemma.TIERS)


class TestRegistryHygiene(unittest.TestCase):
    """The task registry is closed data: known kinds, valid tiers, every
    entry draft-only, tier reasons stated."""

    def test_closed_vocabularies(self):
        for name, entry in medgemma.REGISTRY.items():
            self.assertIn(entry["kind"], medgemma.KINDS)
            self.assertIn(entry["min_tier"], medgemma.TIERS)
            self.assertTrue(entry["draft_only"])
            self.assertTrue(entry["tier_reason"])
        self.assertEqual(set(medgemma.REGISTRY), set(medgemma.REGISTRY))

    def test_tier_order_ranks(self):
        ranks = [medgemma.TIERS[t]["rank"] for t in medgemma.TIER_ORDER]
        self.assertEqual(ranks, sorted(ranks))
        self.assertEqual(len(medgemma.TIER_ORDER), len(medgemma.TIERS))

    def test_unknown_task_refused(self):
        with self.assertRaises(medgemma.MedRefusal) as ctx:
            medgemma.get_task("not-a-task")
        self.assertIn("not-a-task", str(ctx.exception))

    def test_unknown_tier_refused(self):
        entry = medgemma.get_task("cxr-report-draft")
        with self.assertRaises(medgemma.MedRefusal):
            medgemma.check_tier(entry, "not-a-tier")


class TestCannedFixturePinning(unittest.TestCase):
    """The canned fixture digest is computed from the data: any edit
    moves the pin and fails loudly."""

    def test_digest_recomputes(self):
        expect = hashlib.sha256(json.dumps(
            medgemma.CANNED_OUTPUTS, sort_keys=True,
            separators=(",", ":")).encode("utf-8")).hexdigest()
        self.assertEqual(medgemma.CANNED_DIGEST, expect)
        self.assertEqual(medgemma.CANNED_ARTIFACT["sha256"],
                         medgemma.CANNED_DIGEST)

    def test_artifact_contract(self):
        self.assertEqual(medgemma.CANNED_ARTIFACT["fmt"], "ruleset")
        self.assertEqual(medgemma.CANNED_ARTIFACT["licence_class"],
                         "compose-only")
        self.assertTrue(medgemma.CANNED_ARTIFACT["evidence_ref"])

    def test_registration_and_retrieval(self):
        reg = _registry()
        artifact = reg.get(medgemma.CANNED_ARTIFACT["model_id"],
                           medgemma.CANNED_ARTIFACT["version"])
        self.assertEqual(artifact["sha256"], medgemma.CANNED_DIGEST)
        with self.assertRaises(InferlockError):
            medgemma.register_artifacts(reg)  # duplicate refused

    def test_bad_digest_and_fmt_refused(self):
        reg = _registry()
        with self.assertRaises(InferlockError):
            reg.register("bad", version="1.0.0", fmt="ruleset",
                         sha256=medgemma.CANNED_DIGEST.upper(),
                         size_bytes=1, licence_class="compose-only",
                         evidence_ref="t")
        with self.assertRaises(InferlockError):
            reg.register("bad", version="1.0.0", fmt="safetensors",
                         sha256=medgemma.CANNED_DIGEST,
                         size_bytes=1, licence_class="compose-only",
                         evidence_ref="t")


class TestCannedExecutor(unittest.TestCase):
    """Deterministic replay: two runs under one contract are bitwise
    identical; outputs are stamped draft."""

    def test_two_runs_deterministic(self):
        reg = _registry()
        result = medgemma.rerun_and_verify(
            "cxr-report-draft", {"case_ref": "cxr-0001"}, reg,
            executed_at=CLOCK)
        self.assertEqual(result["verdict"]["status"], "deterministic")
        self.assertEqual(result["verdict"]["severity"], "green")
        self.assertEqual(result["first"]["record"]["output_sha256"],
                         result["second"]["record"]["output_sha256"])
        self.assertTrue(result["first"]["draft"])

    def test_unknown_task_executor_refused(self):
        with self.assertRaises(medgemma.MedRefusal):
            medgemma.canned_executor(
                InferenceContract(seed=medgemma.SEED), {"task": "nope"}, {})

    def test_outputs_are_drafts(self):
        for task, output in medgemma.CANNED_OUTPUTS.items():
            self.assertTrue(output["draft"], task)


class TestTierPolicy(unittest.TestCase):
    """Hub-only tasks refuse on the 4B tier and name the evidence."""

    def test_ehr_refused_on_4b(self):
        reg = _registry()
        with self.assertRaises(medgemma.MedRefusal) as ctx:
            medgemma.run_task("ehr-summary-draft", {"note": "x"}, reg,
                              tier="mobile-4b", executed_at=CLOCK)
        self.assertIn("hub-27b", str(ctx.exception))
        self.assertIn("EHR", str(ctx.exception))

    def test_agentic_refused_on_4b(self):
        reg = _registry()
        with self.assertRaises(medgemma.MedRefusal) as ctx:
            medgemma.run_task("agentic-encounter", {"c": "fever"}, reg,
                              tier="mobile-4b", executed_at=CLOCK)
        self.assertIn("AgentClinic", str(ctx.exception))

    def test_siglip_tasks_run_on_encoder_tier(self):
        reg = _registry()
        result = medgemma.run_task("derm-triage", {"image_ref": "d-1"},
                                   reg, tier="siglip-400m",
                                   executed_at=CLOCK)
        self.assertTrue(result["draft"])

    def test_hub_task_runs_on_hub(self):
        reg = _registry()
        result = medgemma.run_task("ehr-summary-draft", {"note": "x"},
                                   reg, tier="hub-27b",
                                   executed_at=CLOCK)
        self.assertEqual(result["tier"], "hub-27b")


class TestStatedRefusals(unittest.TestCase):
    """Commit, weights-absent, runtime-absent, digest-mismatch: each
    refusal names its reason; none silently falls back."""

    def test_commit_refused_names_writegate(self):
        reg = _registry()
        with self.assertRaises(medgemma.MedRefusal) as ctx:
            medgemma.run_task("cxr-report-draft", {}, reg,
                              executed_at=CLOCK, commit=True)
        self.assertIn("writegate", str(ctx.exception))
        self.assertIn("DRAFT-only", str(ctx.exception))

    def test_weights_absent_refusal(self):
        reg = _registry()
        with self.assertRaises(medgemma.MedRefusal) as ctx:
            medgemma.run_task("cxr-report-draft", {}, reg,
                              executor=medgemma.live_executor(),
                              executed_at=CLOCK)
        msg = str(ctx.exception)
        self.assertIn("HAI-DEF", msg)
        self.assertIn("never vendored", msg)
        self.assertIn("no silent fallback", msg)

    def test_runtime_absent_refusal(self):
        reg = _registry()
        provider = {medgemma.CANNED_ARTIFACT["model_id"]:
                    medgemma.CANNED_DIGEST}
        with self.assertRaises(medgemma.MedRefusal) as ctx:
            medgemma.run_task("cxr-report-draft", {}, reg,
                              executor=medgemma.live_executor(
                                  provider=provider),
                              executed_at=CLOCK)
        self.assertIn("ADR-0005", str(ctx.exception))

    def test_digest_mismatch_refused(self):
        reg = _registry()
        provider = {medgemma.CANNED_ARTIFACT["model_id"]: "0" * 64}
        runtime = lambda c, i, a: {"ok": True}
        with self.assertRaises(medgemma.MedRefusal) as ctx:
            medgemma.run_task("cxr-report-draft", {}, reg,
                              executor=medgemma.live_executor(
                                  provider=provider, runtime=runtime),
                              executed_at=CLOCK)
        self.assertIn("checksum is the contract", str(ctx.exception))


class TestDriftAndSampling(unittest.TestCase):
    """A moved contract names config drift red; temperature>0 matching
    outputs is amber luck, never green."""

    def test_seed_drift_named_config(self):
        reg = _registry()
        a = medgemma.run_task("derm-triage", {"image_ref": "d-1"}, reg,
                              contract=InferenceContract(
                                  seed=medgemma.SEED, temperature=0.0),
                              executed_at=CLOCK)
        b = medgemma.run_task("derm-triage", {"image_ref": "d-1"}, reg,
                              contract=InferenceContract(
                                  seed=medgemma.SEED + 1, temperature=0.0),
                              executed_at=CLOCK)
        verdict = medgemma.verify_rerun(a["record"], b["record"])
        self.assertEqual(verdict["status"], "drift")
        self.assertEqual(verdict["layer"], "config")
        self.assertEqual(verdict["severity"], "red")

    def test_sampling_amber_not_green(self):
        reg = _registry()
        contract = InferenceContract(seed=medgemma.SEED, temperature=0.7)
        a = medgemma.run_task("derm-triage", {"image_ref": "d-1"}, reg,
                              contract=contract, executed_at=CLOCK)
        b = medgemma.run_task("derm-triage", {"image_ref": "d-1"}, reg,
                              contract=contract, executed_at=CLOCK)
        verdict = medgemma.verify_rerun(a["record"], b["record"])
        self.assertEqual(verdict["status"], "sampling-config")
        self.assertEqual(verdict["severity"], "amber")
        self.assertTrue(a["record"]["sampling"])


class TestCensus(unittest.TestCase):
    def test_census_shape(self):
        c = medgemma.census()
        self.assertEqual(c["adapter_live"], "medgemma-live")
        self.assertEqual(c["adapter_canned"], "stdlib-canned")
        self.assertEqual(c["licence"]["name"], "HAI-DEF")
        self.assertFalse(c["licence"]["vendored"])
        self.assertFalse(c["weights_present"])
        self.assertEqual(c["tier_count"], 4)
        self.assertEqual(c["entry_count"], len(medgemma.REGISTRY))
        self.assertTrue(c["all_draft_only"])
        self.assertEqual(c["canned_artifact"]["fmt"], "ruleset")
        self.assertEqual(c["canned_artifact"]["sha256"],
                         medgemma.CANNED_DIGEST)


if __name__ == "__main__":
    unittest.main()
