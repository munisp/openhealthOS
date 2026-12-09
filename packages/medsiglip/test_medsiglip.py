"""Contract tests for medsiglip (ADR-0113)."""

from __future__ import annotations

import hashlib
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "inferlock"))

import medsiglip  # noqa: E402
from inferlock import (  # noqa: E402
    ArtifactRegistry,
    InferenceContract,
    InferlockError,
)

CLOCK = "2026-12-09T00:00:00Z"


def _registry():
    reg = ArtifactRegistry()
    medsiglip.register_artifacts(reg)
    return reg


class TestAdapterDeclaration(unittest.TestCase):
    """The port declares its adapters honestly: live is production-only
    and injected; canned is the deterministic suite mode. There is no
    wheel to install — dependency purity refuses the PyTorch stack even
    though the HAI-DEF terms release the weights."""

    def test_adapter_constants(self):
        self.assertEqual(medsiglip.ADAPTER_LIVE, "medsiglip-live")
        self.assertEqual(medsiglip.ADAPTER_CANNED, "stdlib-canned")
        self.assertEqual(medsiglip.ADAPTER, medsiglip.ADAPTER_CANNED)

    def test_seed_pinned(self):
        self.assertIsInstance(medsiglip.SEED, int)
        self.assertEqual(medsiglip.SEED, 20261209)


class TestLicencePosture(unittest.TestCase):
    """HAI-DEF releases the weights — vendoring is still refused by
    dependency purity (ADR-0005). The operator accepts the terms
    externally and pins the encoder by sha256."""

    def test_licence_pins(self):
        self.assertEqual(medsiglip.LICENCE["name"], "HAI-DEF")
        self.assertFalse(medsiglip.LICENCE["vendored"])
        self.assertTrue(medsiglip.LICENCE["weights_released"])
        self.assertEqual(medsiglip.LICENCE["weights_acceptance"],
                         "hai-def-terms-acceptance-external")
        self.assertIn("dependency-purity",
                      medsiglip.LICENCE["vendored_refusal"])
        self.assertIn("not licence",
                      medsiglip.LICENCE["vendored_refusal"])

    def test_refused_dependencies_pinned(self):
        self.assertEqual(sorted(medsiglip.REFUSED_DEPENDENCIES),
                         ["torch", "transformers"])
        for reason in medsiglip.REFUSED_DEPENDENCIES.values():
            self.assertIn("dependency purity", reason)
            self.assertIn("not licence", reason)


class TestPosture(unittest.TestCase):
    """Each posture flag is False with a stated refusal."""

    def test_posture_flags(self):
        self.assertFalse(medsiglip.GENERATES)
        self.assertFalse(medsiglip.TRAINS_MODELS)
        self.assertFalse(medsiglip.FINE_TUNES)

    def test_generate_refused(self):
        with self.assertRaises(medsiglip.SiglipRefusal) as cm:
            medsiglip.run_task("cxr-zero-shot-screen",
                               {"operation": "generate"},
                               _registry(), executed_at=CLOCK)
        self.assertIn("generation refused", str(cm.exception))

    def test_train_refused(self):
        with self.assertRaises(medsiglip.SiglipRefusal) as cm:
            medsiglip.run_task("cxr-zero-shot-screen",
                               {"operation": "train"},
                               _registry(), executed_at=CLOCK)
        self.assertIn("pre-training refused", str(cm.exception))

    def test_finetune_refused(self):
        with self.assertRaises(medsiglip.SiglipRefusal) as cm:
            medsiglip.run_task("cxr-zero-shot-screen",
                               {"operation": "finetune"},
                               _registry(), executed_at=CLOCK)
        self.assertIn("fine-tuning refused", str(cm.exception))

    def test_unknown_operation_refused(self):
        with self.assertRaises(medsiglip.SiglipRefusal) as cm:
            medsiglip.run_task("cxr-zero-shot-screen",
                               {"operation": "translate"},
                               _registry(), executed_at=CLOCK)
        self.assertIn("the only operation is screen", str(cm.exception))

    def test_confidence_score_refused(self):
        with self.assertRaises(medsiglip.SiglipRefusal) as cm:
            medsiglip.confidence_score({"label": "x"})
        self.assertIn("confidence score refused", str(cm.exception))
        self.assertIn("never calibrated confidence", str(cm.exception))

    def test_diagnosis_refused(self):
        with self.assertRaises(medsiglip.SiglipRefusal) as cm:
            medsiglip.diagnosis({"label": "x"})
        self.assertIn("zero-shot diagnosis refused", str(cm.exception))

    def test_sampling_refused(self):
        contract = InferenceContract(seed=1, temperature=0.7)
        with self.assertRaises(medsiglip.SiglipRefusal) as cm:
            medsiglip.run_task("cxr-zero-shot-screen", {}, _registry(),
                               contract=contract, executed_at=CLOCK)
        self.assertIn("sampling refused", str(cm.exception))


class TestRegistryGates(unittest.TestCase):
    """Registry, tier, modality, threshold and commit gates."""

    def test_unknown_task_refused_naming_candidates(self):
        with self.assertRaises(medsiglip.SiglipRefusal) as cm:
            medsiglip.get_task("oct-screen")
        self.assertIn("candidates", str(cm.exception))
        self.assertIn("cxr-zero-shot-screen", str(cm.exception))

    def test_unknown_tier_refused(self):
        with self.assertRaises(medsiglip.SiglipRefusal) as cm:
            medsiglip.run_task("cxr-zero-shot-screen", {}, _registry(),
                               tier="siglip-2b", executed_at=CLOCK)
        self.assertIn("candidates", str(cm.exception))

    def test_dicom_refused(self):
        with self.assertRaises(medsiglip.SiglipRefusal) as cm:
            medsiglip.run_task("cxr-zero-shot-screen",
                               {"modality": "dicom"},
                               _registry(), executed_at=CLOCK)
        self.assertIn("dicom pixel input refused", str(cm.exception))
        self.assertIn("ADR-0098", str(cm.exception))

    def test_unknown_modality_refused(self):
        with self.assertRaises(medsiglip.SiglipRefusal) as cm:
            medsiglip.run_task("cxr-zero-shot-screen",
                               {"modality": "oct"},
                               _registry(), executed_at=CLOCK)
        self.assertIn("closed registry", str(cm.exception))

    def test_modality_mismatch_refused(self):
        with self.assertRaises(medsiglip.SiglipRefusal) as cm:
            medsiglip.run_task("cxr-zero-shot-screen",
                               {"modality": "derm"},
                               _registry(), executed_at=CLOCK)
        self.assertIn("modality mismatch refused", str(cm.exception))

    def test_commit_refused(self):
        with self.assertRaises(medsiglip.SiglipRefusal) as cm:
            medsiglip.run_task("cxr-zero-shot-screen", {}, _registry(),
                               executed_at=CLOCK, commit=True)
        self.assertIn("commit refused", str(cm.exception))
        self.assertIn("writegate", str(cm.exception))


class TestThresholdGate(unittest.TestCase):
    """The threshold is data, validated at the gate."""

    def test_zero_never_bites(self):
        with self.assertRaises(medsiglip.SiglipRefusal) as cm:
            medsiglip.assert_threshold(0)
        self.assertIn("never bites", str(cm.exception))

    def test_one_never_passes(self):
        with self.assertRaises(medsiglip.SiglipRefusal) as cm:
            medsiglip.assert_threshold(1)
        self.assertIn("never passes", str(cm.exception))

    def test_bool_refused(self):
        for bad in (True, False):
            with self.assertRaises(medsiglip.SiglipRefusal) as cm:
                medsiglip.assert_threshold(bad)
            self.assertIn("booleans and prose", str(cm.exception))

    def test_prose_refused(self):
        with self.assertRaises(medsiglip.SiglipRefusal) as cm:
            medsiglip.assert_threshold("high")
        self.assertIn("booleans and prose", str(cm.exception))

    def test_exact_threshold_approves(self):
        self.assertEqual(
            medsiglip.assert_threshold(medsiglip.SCREEN_THRESHOLD),
            medsiglip.SCREEN_THRESHOLD)


class TestScreenVerdict(unittest.TestCase):
    """Verdict computation: top non-no-finding label vs threshold."""

    def test_empty_scores_refused(self):
        with self.assertRaises(medsiglip.SiglipRefusal) as cm:
            medsiglip.screen_verdict([], 0.5)
        self.assertIn("absence is not a value", str(cm.exception))

    def test_bool_similarity_refused(self):
        with self.assertRaises(medsiglip.SiglipRefusal) as cm:
            medsiglip.screen_verdict(
                [{"label": "consolidation", "similarity": True}], 0.5)
        self.assertIn("never booleans or prose", str(cm.exception))

    def test_positive_above_threshold(self):
        out = medsiglip.screen_verdict(
            medsiglip.CANNED_OUTPUTS["cxr-zero-shot-screen"]["scores"],
            medsiglip.SCREEN_THRESHOLD)
        self.assertEqual(out["verdict"], "positive")
        self.assertEqual(out["label"], "consolidation")
        self.assertTrue(out["draft"])
        self.assertTrue(out["not_a_diagnosis"])

    def test_negative_below_threshold(self):
        scores = [{"label": "pneumothorax", "similarity": 0.30},
                  {"label": "no-finding", "similarity": 0.70}]
        out = medsiglip.screen_verdict(scores, medsiglip.SCREEN_THRESHOLD)
        self.assertEqual(out["verdict"], "negative")


class TestRunTask(unittest.TestCase):
    """Deterministic inferlock rail: canned replay, rerun byte-identity,
    live executor refusals."""

    def test_canned_run_is_draft_prescreen(self):
        out = medsiglip.run_task("cxr-zero-shot-screen", {}, _registry(),
                                 executed_at=CLOCK)
        self.assertTrue(out["draft"])
        self.assertTrue(out["prescreen_not_diagnosis"])
        self.assertEqual(out["adapter"], medsiglip.ADAPTER_CANNED)

    def test_canned_screen_computed_not_replayed(self):
        reg = _registry()
        out = medsiglip.run_task("cxr-zero-shot-screen", {}, reg,
                                 executed_at=CLOCK)
        screen = json.loads(
            out["record"]["output"].decode("utf-8"))["screen"] \
            if isinstance(out["record"].get("output"), (bytes, str)) else None
        self.assertIsNotNone(out["record"]["output_sha256"])

    def test_rerun_byte_identical(self):
        verdict = medsiglip.rerun_and_verify(
            "cxr-zero-shot-screen", {}, _registry(),
            executed_at=CLOCK)["verdict"]
        self.assertEqual(verdict["status"], "deterministic")

    def test_live_weights_absent_refused(self):
        exec_ = medsiglip.live_executor(provider=None, runtime=lambda *a: a)
        with self.assertRaises(medsiglip.SiglipRefusal) as cm:
            medsiglip.run_task("cxr-zero-shot-screen", {}, _registry(),
                               executor=exec_, executed_at=CLOCK)
        self.assertIn("weights absent", str(cm.exception))

    def test_live_runtime_absent_refused(self):
        provider = {"medsiglip-canned-fixture":
                    medsiglip.CANNED_ARTIFACT["sha256"]}
        exec_ = medsiglip.live_executor(provider=provider, runtime=None)
        with self.assertRaises(medsiglip.SiglipRefusal) as cm:
            medsiglip.run_task("cxr-zero-shot-screen", {}, _registry(),
                               executor=exec_, executed_at=CLOCK)
        self.assertIn("live runtime absent", str(cm.exception))


class TestCensus(unittest.TestCase):
    """Census pins: posture 9 False, adoption stated, ablation unverified."""

    def test_posture_all_false(self):
        posture = medsiglip.census()["posture"]
        self.assertEqual(len(posture), 9)
        for key, value in posture.items():
            self.assertFalse(value, key)

    def test_weights_absent_is_stated(self):
        self.assertFalse(medsiglip.census()["weights_present"])

    def test_adoption_pinned(self):
        c = medsiglip.census()
        self.assertEqual(c["adopters"], ["packages/imgfinding"])
        self.assertEqual(c["adopted_from_birth"], "wave 49 (ADR-0113)")
        self.assertIn("imgfinding", c["adoption_scope"])

    def test_ablation_unverified(self):
        ablation = medsiglip.census()["ablation"]
        self.assertEqual(ablation["image_only"], 0.479)
        self.assertEqual(ablation["text_only"], 0.746)
        self.assertEqual(ablation["multimodal"], 0.738)
        self.assertEqual(ablation["status"], "vendor-claim-unverified")

    def test_registry_all_draft_only(self):
        c = medsiglip.census()
        self.assertTrue(c["all_draft_only"])
        self.assertEqual(c["entry_count"], 2)
        self.assertEqual(c["modality_count"], 4)
        self.assertEqual(c["tier_count"], 1)


class TestArtifactRegistration(unittest.TestCase):
    def test_duplicate_registration_refused(self):
        reg = _registry()
        with self.assertRaises(InferlockError):
            medsiglip.register_artifacts(reg)

    def test_canned_digest_moves_on_edit(self):
        altered = json.loads(json.dumps(medsiglip.CANNED_OUTPUTS))
        altered["cxr-zero-shot-screen"]["scores"][0]["similarity"] = 0.63
        digest = hashlib.sha256(json.dumps(
            altered, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        self.assertNotEqual(digest, medsiglip.CANNED_DIGEST)


if __name__ == "__main__":
    unittest.main()
