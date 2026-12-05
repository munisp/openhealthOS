"""Contract tests for mjepa (ADR-0100)."""

from __future__ import annotations

import hashlib
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "inferlock"))

import mjepa  # noqa: E402
from inferlock import (  # noqa: E402
    ArtifactRegistry,
    InferenceContract,
    InferlockError,
)

CLOCK = "2026-12-06T00:00:00Z"


def _registry():
    reg = ArtifactRegistry()
    mjepa.register_artifacts(reg)
    return reg


class TestAdapterDeclaration(unittest.TestCase):
    """The port declares its adapters honestly: live is production-only
    and injected; canned is the deterministic suite mode. There is no
    wheel to install — dependency purity refuses the PyTorch stack even
    though the MIT licence would permit vendoring."""

    def test_adapter_constants(self):
        self.assertEqual(mjepa.ADAPTER_LIVE, "mjepa-live")
        self.assertEqual(mjepa.ADAPTER_CANNED, "stdlib-canned")
        self.assertEqual(mjepa.ADAPTER, mjepa.ADAPTER_CANNED)

    def test_seed_pinned(self):
        self.assertIsInstance(mjepa.SEED, int)
        self.assertEqual(mjepa.SEED, 20261206)


class TestLicencePosture(unittest.TestCase):
    """MIT is permissive — vendoring is allowed by licence and STILL
    refused by dependency purity (ADR-0005). Meta publishes training
    code, NOT checkpoints."""

    def test_licence_pins(self):
        self.assertEqual(mjepa.LICENCE["name"], "MIT")
        self.assertFalse(mjepa.LICENCE["vendored"])
        self.assertTrue(mjepa.LICENCE["redistribute"])
        self.assertFalse(mjepa.LICENCE["weights_released"])
        self.assertEqual(mjepa.LICENCE["weights_acceptance"],
                         "operator-trains-or-pins")
        self.assertIn("dependency-purity", mjepa.LICENCE["vendored_refusal"])
        self.assertIn("not licence", mjepa.LICENCE["vendored_refusal"])

    def test_weights_absent_by_default(self):
        self.assertFalse(mjepa.weights_present())
        self.assertFalse(mjepa.weights_present(None))
        self.assertTrue(mjepa.weights_present({"m": "sha"}))

    def test_live_manifest_operator_pinned(self):
        self.assertEqual(len(mjepa.LIVE_MANIFEST), 2)
        for entry in mjepa.LIVE_MANIFEST:
            self.assertNotIn("sha256", entry)
            self.assertEqual(entry["licence_class"], "compose-only")
            self.assertIn(entry["tier"], mjepa.TIERS)


class TestPosturePins(unittest.TestCase):
    """Posture is data: non-generative, non-training, frozen-only, and
    raw media never egresses."""

    def test_posture_false_pins(self):
        self.assertFalse(mjepa.GENERATES)
        self.assertFalse(mjepa.TRAINS_MODELS)
        self.assertFalse(mjepa.FINE_TUNES)

    def test_refusal_texts_name_reasons(self):
        self.assertIn("GENERATES=False", mjepa.GENERATION_REFUSAL)
        self.assertIn("TRAINS_MODELS=False", mjepa.TRAINING_REFUSAL)
        self.assertIn("FINE_TUNES=False", mjepa.FINETUNE_REFUSAL)
        self.assertIn("encoders do not sample", mjepa.SAMPLING_REFUSAL)
        self.assertIn("ADR-0098", mjepa.DICOM_REFUSAL)

    def test_privacy_pins(self):
        self.assertFalse(mjepa.PRIVACY["raw_media_egress"])
        self.assertIn("embeddings", mjepa.PRIVACY["egress"])
        self.assertIn("biometric PHI", mjepa.PRIVACY["note"])


class TestRegistryHygiene(unittest.TestCase):
    """The task registry is closed data: known kinds, valid tiers,
    declared modalities, every entry draft-only, tier reasons stated."""

    def test_closed_vocabularies(self):
        for name, entry in mjepa.REGISTRY.items():
            self.assertIn(entry["kind"], mjepa.KINDS)
            self.assertIn(entry["min_tier"], mjepa.TIERS)
            self.assertIn(entry["modality"], mjepa.MODALITIES)
            self.assertTrue(entry["draft_only"])
            self.assertTrue(entry["tier_reason"])
        self.assertEqual(len(mjepa.MODALITIES), 3)

    def test_tier_order_ranks(self):
        ranks = [mjepa.TIERS[t]["rank"] for t in mjepa.TIER_ORDER]
        self.assertEqual(ranks, sorted(ranks))
        self.assertEqual(len(mjepa.TIER_ORDER), len(mjepa.TIERS))

    def test_shared_encoder_all_modalities(self):
        """The architecture's claim: ONE encoder serves all three
        modalities — every tier lists the full modality registry."""
        for tier in mjepa.TIERS.values():
            self.assertEqual(tier["modalities"], list(mjepa.MODALITIES))
            self.assertEqual(tier["kind"], "encoder")

    def test_unknown_task_refused_names_candidates(self):
        with self.assertRaises(mjepa.JepaRefusal) as ctx:
            mjepa.get_task("not-a-task")
        self.assertIn("not-a-task", str(ctx.exception))
        self.assertIn("cough-audio-screening", str(ctx.exception))

    def test_unknown_tier_refused(self):
        entry = mjepa.get_task("cough-audio-screening")
        with self.assertRaises(mjepa.JepaRefusal):
            mjepa.check_tier(entry, "not-a-tier")


class TestCannedFixturePinning(unittest.TestCase):
    """The canned fixture digest is computed from the data: any edit
    moves the pin and fails loudly."""

    def test_digest_recomputes(self):
        expect = hashlib.sha256(json.dumps(
            mjepa.CANNED_OUTPUTS, sort_keys=True,
            separators=(",", ":")).encode("utf-8")).hexdigest()
        self.assertEqual(mjepa.CANNED_DIGEST, expect)
        self.assertEqual(mjepa.CANNED_ARTIFACT["sha256"],
                         mjepa.CANNED_DIGEST)

    def test_artifact_contract(self):
        self.assertEqual(mjepa.CANNED_ARTIFACT["fmt"], "ruleset")
        self.assertEqual(mjepa.CANNED_ARTIFACT["licence_class"],
                         "compose-only")
        self.assertTrue(mjepa.CANNED_ARTIFACT["evidence_ref"])

    def test_registration_and_retrieval(self):
        reg = _registry()
        artifact = reg.get(mjepa.CANNED_ARTIFACT["model_id"],
                           mjepa.CANNED_ARTIFACT["version"])
        self.assertEqual(artifact["sha256"], mjepa.CANNED_DIGEST)
        with self.assertRaises(InferlockError):
            mjepa.register_artifacts(reg)  # duplicate refused

    def test_bad_digest_and_fmt_refused(self):
        reg = _registry()
        with self.assertRaises(InferlockError):
            reg.register("bad", version="1.0.0", fmt="ruleset",
                         sha256=mjepa.CANNED_DIGEST.upper(),
                         size_bytes=1, licence_class="compose-only",
                         evidence_ref="t")
        with self.assertRaises(InferlockError):
            reg.register("bad", version="1.0.0", fmt="safetensors",
                         sha256=mjepa.CANNED_DIGEST,
                         size_bytes=1, licence_class="compose-only",
                         evidence_ref="t")


class TestCannedExecutor(unittest.TestCase):
    """Deterministic replay: two runs under one contract are bitwise
    identical; outputs are stamped draft features."""

    def test_two_runs_deterministic(self):
        reg = _registry()
        result = mjepa.rerun_and_verify(
            "cough-audio-screening", {"encounter_ref": "cough-0007",
                                      "modality": "audio"},
            reg, executed_at=CLOCK)
        self.assertEqual(result["verdict"]["status"], "deterministic")
        self.assertEqual(result["verdict"]["severity"], "green")
        self.assertEqual(result["first"]["record"]["output_sha256"],
                         result["second"]["record"]["output_sha256"])
        self.assertTrue(result["first"]["draft"])
        self.assertTrue(result["first"]["features_not_verdicts"])

    def test_unknown_task_executor_refused(self):
        with self.assertRaises(mjepa.JepaRefusal):
            mjepa.canned_executor(
                InferenceContract(seed=mjepa.SEED), {"task": "nope"}, {})

    def test_outputs_are_drafts(self):
        for task, output in mjepa.CANNED_OUTPUTS.items():
            self.assertTrue(output["draft"], task)


class TestTierPolicy(unittest.TestCase):
    """Hub-only tasks refuse on the facility tier and name the
    evidence."""

    def test_ministry_retrieval_refused_on_300m(self):
        reg = _registry()
        with self.assertRaises(mjepa.JepaRefusal) as ctx:
            mjepa.run_task("ministry-av-retrieval",
                           {"query_ref": "q-1", "modality": "audio-video"},
                           reg, tier="vitl-300m", executed_at=CLOCK)
        self.assertIn("vitg-1b", str(ctx.exception))
        self.assertIn("45.44", str(ctx.exception))

    def test_facility_tasks_run_on_300m(self):
        reg = _registry()
        result = mjepa.run_task("voice-triage-embedding",
                                {"call_ref": "c-1", "modality": "audio"},
                                reg, tier="vitl-300m", executed_at=CLOCK)
        self.assertTrue(result["draft"])

    def test_hub_task_runs_on_hub(self):
        reg = _registry()
        result = mjepa.run_task("ministry-av-retrieval",
                                {"query_ref": "q-1",
                                 "modality": "audio-video"},
                                reg, tier="vitg-1b", executed_at=CLOCK)
        self.assertEqual(result["tier"], "vitg-1b")


class TestModalityGate(unittest.TestCase):
    """The modality is declared, never sniffed; DICOM pixels refuse
    upstream; mismatches refuse."""

    def test_dicom_refused_names_adr(self):
        reg = _registry()
        with self.assertRaises(mjepa.JepaRefusal) as ctx:
            mjepa.run_task("cough-audio-screening",
                           {"modality": "dicom", "series_ref": "s-1"},
                           reg, executed_at=CLOCK)
        self.assertIn("ADR-0098", str(ctx.exception))
        self.assertIn("operator renders upstream", str(ctx.exception))

    def test_unknown_modality_refused_names_candidates(self):
        reg = _registry()
        with self.assertRaises(mjepa.JepaRefusal) as ctx:
            mjepa.run_task("cough-audio-screening",
                           {"modality": "text"}, reg, executed_at=CLOCK)
        self.assertIn("audio", str(ctx.exception))
        self.assertIn("audio-video", str(ctx.exception))

    def test_mismatch_refused(self):
        reg = _registry()
        with self.assertRaises(mjepa.JepaRefusal) as ctx:
            mjepa.run_task("cough-audio-screening",
                           {"modality": "video"}, reg, executed_at=CLOCK)
        self.assertIn("training objective", str(ctx.exception))


class TestOperationGate(unittest.TestCase):
    """Posture refusals: generation, training, fine-tuning, unknown
    operations."""

    def _refusal(self, op):
        reg = _registry()
        with self.assertRaises(mjepa.JepaRefusal) as ctx:
            mjepa.run_task("cough-audio-screening",
                           {"modality": "audio", "operation": op},
                           reg, executed_at=CLOCK)
        return str(ctx.exception)

    def test_generate_refused(self):
        self.assertIn("GENERATES=False", self._refusal("generate"))

    def test_train_refused(self):
        self.assertIn("TRAINS_MODELS=False", self._refusal("train"))
        self.assertIn("SLURM", self._refusal("train"))

    def test_finetune_refused(self):
        self.assertIn("FINE_TUNES=False", self._refusal("finetune"))

    def test_unknown_operation_refused(self):
        self.assertIn("embed", self._refusal("summarize"))


class TestStatedRefusals(unittest.TestCase):
    """Commit, weights-absent, runtime-absent, digest-mismatch: each
    refusal names its reason; none silently falls back."""

    def test_commit_refused_names_writegate(self):
        reg = _registry()
        with self.assertRaises(mjepa.JepaRefusal) as ctx:
            mjepa.run_task("cough-audio-screening",
                           {"modality": "audio"}, reg,
                           executed_at=CLOCK, commit=True)
        self.assertIn("writegate", str(ctx.exception))
        self.assertIn("DRAFT-only", str(ctx.exception))
        self.assertIn("features, never verdicts", str(ctx.exception))

    def test_weights_absent_refusal(self):
        reg = _registry()
        with self.assertRaises(mjepa.JepaRefusal) as ctx:
            mjepa.run_task("cough-audio-screening",
                           {"modality": "audio"}, reg,
                           executor=mjepa.live_executor(),
                           executed_at=CLOCK)
        msg = str(ctx.exception)
        self.assertIn("no pretrained checkpoints", msg)
        self.assertIn("no silent fallback", msg)

    def test_runtime_absent_refusal(self):
        reg = _registry()
        provider = {mjepa.CANNED_ARTIFACT["model_id"]:
                    mjepa.CANNED_DIGEST}
        with self.assertRaises(mjepa.JepaRefusal) as ctx:
            mjepa.run_task("cough-audio-screening",
                           {"modality": "audio"}, reg,
                           executor=mjepa.live_executor(
                               provider=provider),
                           executed_at=CLOCK)
        self.assertIn("ADR-0005", str(ctx.exception))

    def test_digest_mismatch_refused(self):
        reg = _registry()
        provider = {mjepa.CANNED_ARTIFACT["model_id"]: "0" * 64}
        runtime = lambda c, i, a: {"ok": True}
        with self.assertRaises(mjepa.JepaRefusal) as ctx:
            mjepa.run_task("cough-audio-screening",
                           {"modality": "audio"}, reg,
                           executor=mjepa.live_executor(
                               provider=provider, runtime=runtime),
                           executed_at=CLOCK)
        self.assertIn("checksum is the contract", str(ctx.exception))

    def test_sampling_contract_refused(self):
        """Encoders do not sample: temperature>0 is a stated refusal,
        never an amber verdict."""
        reg = _registry()
        contract = InferenceContract(seed=mjepa.SEED, temperature=0.7)
        with self.assertRaises(mjepa.JepaRefusal) as ctx:
            mjepa.run_task("cough-audio-screening",
                           {"modality": "audio"}, reg,
                           contract=contract, executed_at=CLOCK)
        self.assertIn("encoders do not sample", str(ctx.exception))


class TestDrift(unittest.TestCase):
    """A moved contract names config drift red."""

    def test_seed_drift_named_config(self):
        reg = _registry()
        a = mjepa.run_task("cough-audio-screening",
                           {"modality": "audio"}, reg,
                           contract=InferenceContract(
                               seed=mjepa.SEED, temperature=0.0),
                           executed_at=CLOCK)
        b = mjepa.run_task("cough-audio-screening",
                           {"modality": "audio"}, reg,
                           contract=InferenceContract(
                               seed=mjepa.SEED + 1, temperature=0.0),
                           executed_at=CLOCK)
        verdict = mjepa.verify_rerun(a["record"], b["record"])
        self.assertEqual(verdict["status"], "drift")
        self.assertEqual(verdict["layer"], "config")
        self.assertEqual(verdict["severity"], "red")


class TestCensus(unittest.TestCase):
    def test_census_shape(self):
        c = mjepa.census()
        self.assertEqual(c["adapter_live"], "mjepa-live")
        self.assertEqual(c["adapter_canned"], "stdlib-canned")
        self.assertEqual(c["licence"]["name"], "MIT")
        self.assertFalse(c["licence"]["vendored"])
        self.assertFalse(c["licence"]["weights_released"])
        self.assertFalse(c["weights_present"])
        self.assertEqual(c["posture"],
                         {"generates": False, "trains_models": False,
                          "fine_tunes": False})
        self.assertFalse(c["privacy"]["raw_media_egress"])
        self.assertEqual(c["modality_count"], 3)
        self.assertEqual(c["tier_count"], 2)
        self.assertEqual(c["entry_count"], len(mjepa.REGISTRY))
        self.assertTrue(c["all_draft_only"])
        self.assertEqual(c["canned_artifact"]["fmt"], "ruleset")
        self.assertEqual(c["canned_artifact"]["sha256"],
                         mjepa.CANNED_DIGEST)


if __name__ == "__main__":
    unittest.main()
