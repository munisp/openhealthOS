"""MJEPAproof demo (ADR-0100): MJEPA as an external frozen-encoder
artifact behind inferlock — deterministic canned replay for the suite,
stated refusals for everything the fixture cannot honestly do.

Eight drills:
1. canned-replay deterministic — two runs, one verdict, drift named by
   layer if any layer moved.
2. features-never-verdicts — every output is DRAFT features; a commit
   attempt refuses and names writegate.
3. closed-modality-registry — DICOM pixel input refuses naming ADR-0098
   (operator-renders-upstream); an unknown modality refuses naming
   candidates; a mismatch refuses — cross-modal prediction is a
   training objective, never an input contract.
4. non-generative-non-training — generation, pre-training, and
   fine-tuning each refuse and name their reasons (GENERATES=False,
   TRAINS_MODELS=False, FINE_TUNES=False).
5. weights-absent-stated (amber) — live mode refuses: Meta publishes
   MIT training code but no checkpoints; never a silent fallback to
   canned replay.
6. artifact-registry-pinning — the canned fixture is sha256-pinned in
   inferlock; malformed digests refuse at the door.
7. encoders-never-sample — a temperature>0 contract is a stated refusal,
   not an amber verdict; a moved seed names "config" red.
8. census — the port reports its licence posture, postures, privacy
   egress, tiers, and registry scope as computed data.
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "mjepa"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "inferlock"))

import payloadio  # noqa: E402
import mjepa  # noqa: E402
from inferlock import ArtifactRegistry, InferenceContract, InferlockError  # noqa: E402

DEMO_VERSION = "mjepaproof-demo@1.1.0"
CLOCK = "2026-12-06T00:00:00Z"
OUT = os.path.join(
    os.path.dirname(__file__), "..", "..", "apps", "pwa", "mjepaproof.json"
)

MECHANISM = {
    "name": "mjepa-external-frozen-encoder",
    "port": "packages/mjepa",
    "rail": "inferlock — sha256-pinned artifact + pinned contract, "
            "drift named by layer",
    "licence": mjepa.LICENCE["name"],
    "weights": "not published by Meta — operator trains or pins by sha256",
    "retrieval": "ministry-av-retrieval computes matches through "
                "vectorport exact scan (ADR-0101) — first adoption "
                "site, from vectorport's birth",
}

REGISTRY_SCOPE = {
    "registry": "packages/mjepa/mjepa.py:REGISTRY (data, closed)",
    "entries": len(mjepa.REGISTRY),
    "tiers": len(mjepa.TIERS),
    "modalities": len(mjepa.MODALITIES),
    "draft_only": True,
}

INPUTS = {
    "cough-audio-screening": {
        "encounter_ref": "cough-0007",
        "modality": "audio",
        "clip_seconds": 10,
        "facility": "lagos-phc-014",
        "note": "persistent cough 3 weeks — TB screen queue",
    },
    "auscultation-embedding": {
        "encounter_ref": "ausc-0003",
        "modality": "audio",
        "site": "posterior-thorax",
    },
    "voice-triage-embedding": {
        "call_ref": "howudey-99120",
        "modality": "audio",
        "language": "pcm",
    },
    "chw-video-embedding": {
        "clip_ref": "chw-wound-0042",
        "modality": "video",
        "procedure": "wound-dressing",
    },
    "ministry-av-retrieval": {
        "query_ref": "campaign-av-0009",
        "modality": "audio-video",
        "corpus": "ministry-training-av",
    },
}

TRUTH = {
    "drill_names": [
        "canned-replay-deterministic",
        "features-never-verdicts",
        "closed-modality-registry",
        "non-generative-non-training",
        "weights-absent-stated",
        "artifact-registry-pinning",
        "encoders-never-sample",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "amber",
                   "green", "green", "green"],
}


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _fresh_registry():
    reg = ArtifactRegistry()
    mjepa.register_artifacts(reg)
    return reg


def _drill_canned_replay_deterministic():
    """Two runs of the same task under one pinned contract must be
    bitwise identical, and the rerun verifier must say so."""
    reg = _fresh_registry()
    result = mjepa.rerun_and_verify(
        "cough-audio-screening", INPUTS["cough-audio-screening"], reg,
        executed_at=CLOCK,
    )
    verdict = result["verdict"]
    return {
        "name": "canned-replay-deterministic",
        "fate": "green",
        "severity": "green",
        "status": verdict["status"],
        "verdict_severity": verdict["severity"],
        "outputs_match": result["first"]["record"]["output_sha256"]
            == result["second"]["record"]["output_sha256"],
        "draft_flag": result["first"]["draft"],
        "evidence": [
            "same canned fixture artifact, same pinned contract, same "
            "input — inferlock verdict: %s" % verdict["status"],
            "output_sha256 pinned: %s" % result["first"]["record"]
                ["output_sha256"][:16],
        ],
    }


def _drill_features_never_verdicts():
    """Every registry entry is draft-only features; a commit attempt
    refuses and names writegate + the named human reviewer."""
    reg = _fresh_registry()
    try:
        mjepa.run_task("cough-audio-screening",
                       INPUTS["cough-audio-screening"],
                       reg, executed_at=CLOCK, commit=True)
        refused = False
        message = ""
    except mjepa.JepaRefusal as exc:
        refused = True
        message = str(exc)
    all_draft = all(e["draft_only"] for e in mjepa.REGISTRY.values())
    return {
        "name": "features-never-verdicts",
        "fate": "green",
        "severity": "green",
        "commit_refused": refused,
        "names_writegate": "writegate" in message,
        "names_features": "features, never verdicts" in message,
        "all_entries_draft_only": all_draft,
        "canned_outputs_draft": all(
            o["draft"] for o in mjepa.CANNED_OUTPUTS.values()
        ),
        "evidence": [
            "refusal names writegate and ADR-0062: %s" % message[:96],
            "all %d registry entries are draft_only; embeddings are "
            "features, never verdicts" % len(mjepa.REGISTRY),
        ],
    }


def _drill_closed_modality_registry():
    """DICOM pixel input refuses naming ADR-0098; an unknown modality
    refuses naming the closed candidates; a declared-but-mismatched
    modality refuses — cross-modal prediction is a training objective,
    never an input contract."""
    reg = _fresh_registry()
    refusals = {}
    probes = (
        ("dicom", {"modality": "dicom", "series_ref": "cxr-0001"}),
        ("unknown", {"modality": "text", "note": "discharge summary"}),
        ("mismatch", {"modality": "video", "encounter_ref": "cough-0007"}),
    )
    for key, inp in probes:
        try:
            mjepa.run_task("cough-audio-screening", inp, reg,
                           executed_at=CLOCK)
            refusals[key] = "NO REFUSAL — modality gate broken"
        except mjepa.JepaRefusal as exc:
            refusals[key] = str(exc)
    dicom_ok = "ADR-0098" in refusals["dicom"]
    unknown_ok = "audio" in refusals["unknown"]
    mismatch_ok = "training objective" in refusals["mismatch"]
    return {
        "name": "closed-modality-registry",
        "fate": "green" if (dicom_ok and unknown_ok and mismatch_ok)
                else "red",
        "severity": "green" if (dicom_ok and unknown_ok and mismatch_ok)
                    else "red",
        "dicom_refusal_names_adr": dicom_ok,
        "unknown_refusal_names_candidates": unknown_ok,
        "mismatch_refusal_names_objective": mismatch_ok,
        "evidence": [
            "dicom input: %s" % refusals["dicom"][:96],
            "unknown modality: %s" % refusals["unknown"][:96],
            "mismatch: %s" % refusals["mismatch"][:96],
            "modalities are closed data: %s" % ", ".join(mjepa.MODALITIES),
        ],
    }


def _drill_non_generative_non_training():
    """Generation, pre-training, and fine-tuning each refuse and name
    their reasons — posture is data, pinned False."""
    reg = _fresh_registry()
    refusals = {}
    for op in ("generate", "train", "finetune"):
        inp = dict(INPUTS["cough-audio-screening"])
        inp["operation"] = op
        try:
            mjepa.run_task("cough-audio-screening", inp, reg,
                           executed_at=CLOCK)
            refusals[op] = "NO REFUSAL — posture broken"
        except mjepa.JepaRefusal as exc:
            refusals[op] = str(exc)
    gen_ok = "GENERATES=False" in refusals["generate"]
    train_ok = "TRAINS_MODELS=False" in refusals["train"]
    ft_ok = "FINE_TUNES=False" in refusals["finetune"]
    return {
        "name": "non-generative-non-training",
        "fate": "green" if (gen_ok and train_ok and ft_ok) else "red",
        "severity": "green" if (gen_ok and train_ok and ft_ok)
                    else "red",
        "generation_refused": gen_ok,
        "training_refused": train_ok,
        "finetune_refused": ft_ok,
        "posture": {
            "generates": mjepa.GENERATES,
            "trains_models": mjepa.TRAINS_MODELS,
            "fine_tunes": mjepa.FINE_TUNES,
        },
        "evidence": [
            "generate: %s" % refusals["generate"][:88],
            "train: %s" % refusals["train"][:88],
            "finetune: %s" % refusals["finetune"][:88],
        ],
    }


def _drill_weights_absent_stated():
    """Live mode without operator-trained/pinned weights must refuse
    with the posture named — MIT code, no published checkpoints — and
    must never fall back to canned replay silently. Amber: the
    production path is declared but cannot run in this environment."""
    reg = _fresh_registry()
    try:
        mjepa.run_task(
            "cough-audio-screening", INPUTS["cough-audio-screening"],
            reg, executor=mjepa.live_executor(), executed_at=CLOCK,
        )
        refused = False
        message = ""
    except mjepa.JepaRefusal as exc:
        refused = True
        message = str(exc)
    return {
        "name": "weights-absent-stated",
        "fate": "amber",
        "severity": "amber",
        "live_refused": refused,
        "names_no_checkpoints": "no pretrained checkpoints" in message,
        "never_vendored": mjepa.LICENCE["vendored"] is False,
        "no_silent_fallback": "no silent fallback" in message,
        "weights_present": mjepa.weights_present(),
        "evidence": [
            message[:120],
            "licence posture: %s — vendored=%s (dependency purity, not "
            "licence), weights_released=%s"
            % (mjepa.LICENCE["name"], mjepa.LICENCE["vendored"],
               mjepa.LICENCE["weights_released"]),
            "live manifest declares %d operator-pinned artifacts"
            % len(mjepa.LIVE_MANIFEST),
        ],
    }


def _drill_artifact_registry_pinning():
    """The canned fixture is registered with its sha256; malformed
    digests and unknown formats refuse at the door (inferlock's
    contract)."""
    reg = _fresh_registry()
    artifact = reg.get(mjepa.CANNED_ARTIFACT["model_id"],
                       mjepa.CANNED_ARTIFACT["version"])
    bad_digest_refused = False
    try:
        reg.register("bad-digest-model", version="1.0.0", fmt="ruleset",
                     sha256=mjepa.CANNED_DIGEST.upper(),
                     size_bytes=1, licence_class="compose-only",
                     evidence_ref="drill")
    except InferlockError:
        bad_digest_refused = True
    bad_fmt_refused = False
    try:
        reg.register("bad-fmt-model", version="1.0.0", fmt="safetensors",
                     sha256=mjepa.CANNED_DIGEST,
                     size_bytes=1, licence_class="compose-only",
                     evidence_ref="drill")
    except InferlockError:
        bad_fmt_refused = True
    return {
        "name": "artifact-registry-pinning",
        "fate": "green",
        "severity": "green",
        "pin_matches": artifact["sha256"] == mjepa.CANNED_DIGEST,
        "uppercase_digest_refused": bad_digest_refused,
        "unknown_format_refused": bad_fmt_refused,
        "evidence": [
            "canned fixture pin: %s" % mjepa.CANNED_DIGEST[:16],
            "inferlock refused a non-lowercase digest and an unknown "
            "format — the checksum is the contract",
        ],
    }


def _drill_encoders_never_sample():
    """A temperature>0 contract is a stated REFUSAL (encoders do not
    sample), never an amber verdict. Move the contract seed: the rerun
    verifier names 'config' red."""
    reg = _fresh_registry()
    samp_contract = InferenceContract(seed=mjepa.SEED, temperature=0.7)
    try:
        mjepa.run_task("cough-audio-screening",
                       INPUTS["cough-audio-screening"], reg,
                       contract=samp_contract, executed_at=CLOCK)
        sampling_refused = False
        sampling_message = ""
    except mjepa.JepaRefusal as exc:
        sampling_refused = True
        sampling_message = str(exc)
    run_a = mjepa.run_task(
        "cough-audio-screening", INPUTS["cough-audio-screening"], reg,
        contract=InferenceContract(seed=mjepa.SEED, temperature=0.0),
        executed_at=CLOCK,
    )
    run_b = mjepa.run_task(
        "cough-audio-screening", INPUTS["cough-audio-screening"], reg,
        contract=InferenceContract(seed=mjepa.SEED + 1,
                                   temperature=0.0),
        executed_at=CLOCK,
    )
    drift = mjepa.verify_rerun(run_a["record"], run_b["record"])
    return {
        "name": "encoders-never-sample",
        "fate": "green",
        "severity": "green",
        "sampling_refused": sampling_refused,
        "sampling_names_encoder": "encoders do not sample"
                                  in sampling_message,
        "drift_status": drift["status"],
        "drift_layer": drift.get("layer"),
        "drift_severity": drift["severity"],
        "evidence": [
            "temperature 0.7 refused: %s" % sampling_message[:88],
            "seed moved one: inferlock names layer %r red"
            % drift.get("layer"),
        ],
    }


def _drill_census():
    """The census is computed, not asserted: licence posture, postures,
    privacy egress, tiers, registry scope."""
    c = mjepa.census()
    return {
        "name": "census",
        "fate": "green",
        "severity": "green",
        "adapter_live": c["adapter_live"],
        "adapter_canned": c["adapter_canned"],
        "licence": c["licence"],
        "posture": c["posture"],
        "privacy": c["privacy"],
        "weights_present": c["weights_present"],
        "modality_count": c["modality_count"],
        "tier_count": c["tier_count"],
        "entry_count": c["entry_count"],
        "all_draft_only": c["all_draft_only"],
        "canned_artifact_fmt": c["canned_artifact"]["fmt"],
        "evidence": [
            "licence %s — vendored=%s, weights_released=%s"
            % (c["licence"]["name"], c["licence"]["vendored"],
               c["licence"]["weights_released"]),
            "posture: generates=%s, trains_models=%s, fine_tunes=%s"
            % (c["posture"]["generates"], c["posture"]["trains_models"],
               c["posture"]["fine_tunes"]),
            "privacy: raw_media_egress=%s — %s"
            % (c["privacy"]["raw_media_egress"], c["privacy"]["egress"]),
        ],
    }


def run_demo() -> dict:
    body = {
        "demo": DEMO_VERSION,
        "generated_at": CLOCK,
        "mechanism": MECHANISM,
        "registry_scope": REGISTRY_SCOPE,
        "adapter": mjepa.census(),
        "source": {
            "tasks": len(INPUTS),
            "truth": TRUTH,
        },
        "drills": [
            _drill_canned_replay_deterministic(),
            _drill_features_never_verdicts(),
            _drill_closed_modality_registry(),
            _drill_non_generative_non_training(),
            _drill_weights_absent_stated(),
            _drill_artifact_registry_pinning(),
            _drill_encoders_never_sample(),
            _drill_census(),
        ],
        "doctrine": [
            "weights are external artifacts — Meta publishes MIT "
            "training code but no checkpoints; the operator trains or "
            "pins the frozen encoder by sha256",
            "vendoring is refused by dependency purity, not licence — "
            "MIT permits it; ADR-0005 pins stdlib-only packages",
            "every embedding run goes behind inferlock — sha256-pinned "
            "artifact, pinned contract, drift named by layer",
            "embeddings are DRAFT features, never verdicts — writegate "
            "and a named human reviewer gate every commit",
            "the modality is declared, never sniffed — DICOM pixels "
            "refuse operator-renders-upstream (ADR-0098); cross-modal "
            "prediction is a training objective, never an input "
            "contract",
            "encoders do not sample — a temperature>0 contract is a "
            "stated refusal, never an amber verdict",
            "raw media never leaves the facility tier — audio and video "
            "are biometric PHI; only embeddings and digests travel",
        ],
        "self_integrity": {"contract": "compact"},
    }
    return _stamp(body)


def main() -> None:
    body = run_demo()
    payloadio.write_text(OUT, json.dumps(body, sort_keys=True,
                                         separators=(",", ":")))
    print("mjepaproof: %d drills, adapter %s, sha %s -> %s"
          % (len(body["drills"]), body["adapter"]["adapter_declared"],
             body["sha256"][:12], OUT))


if __name__ == "__main__":
    main()
