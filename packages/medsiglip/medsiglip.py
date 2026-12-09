"""MedSigLIP external-encoder port (ADR-0113).

MedSigLIP (Google Health, ~400M-parameter SigLIP medical image-text
encoder) is integrated as an EXTERNAL inference artifact behind
inferlock — never vendored, never embedded, never trained here.

Doctrines honoured:
- ADR-0113 / posture: the MedSigLIP weights are published under the
  Health AI Developer Foundations (HAI-DEF) terms — released, but the
  operator accepts the terms externally and pins the weights by sha256
  in the artifact registry. The refusal to vendor is dependency purity,
  not licence (ADR-0005 pins stdlib-only packages; a PyTorch/transformers
  runtime is never embedded — REFUSED_DEPENDENCIES is data).
- ADR-0071 / inferlock: every screening run goes through inferlock.run
  with a sha256-pinned artifact and a pinned contract; drift is named by
  layer. Encoders do not sample — temperature>0 refuses.
- ADR-0062 / writegate: every output is DRAFT-only screening features.
  Zero-shot scores are cosine similarity between image and label
  embeddings — SIMILARITY, never calibrated confidence
  (CONFIDENCE_SCORED=False). A draft never commits; a named human
  reviewer through writegate gates every commit.
- ADR-0104 / imgfinding: zero-shot screening is a PRE-SCREEN, not a
  finding — findings still mint through imgfinding's propose/ratify
  rail (DRAFT_IS_DIAGNOSIS=False; ZERO_SHOT_IS_DIAGNOSIS=False).
  imgfinding@1.1.0 adopts this port for its prescreen_report — a seam
  unadopted by its own estate is decoration.
- ADR-0098 / estate coherence: MedSigLIP reads rendered images, never
  DICOM pixels — DICOMPort never decodes pixels, so a DICOM input
  refuses operator-renders-upstream, naming the ADR.
- Ablation evidence as data: the published ablation (image-only 0.479
  vs text-only 0.746 vs multimodal 0.738) is pinned as vendor-claimed
  UNVERIFIED evidence — the estate cites it, never graduates it, until
  an estate measurement exists (ADR-0045: a claim you can't recompute
  is a benchmark rumour).
- Privacy as data: medical images are PHI. Raw images never leave the
  facility tier; only embeddings and sha256 digests travel.
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "inferlock"))

from inferlock import (  # noqa: E402
    ArtifactRegistry,
    InferenceContract,
    InferlockError,
    run as _inferlock_run,
    verify_rerun,
)

__version__ = "1.0.0"

# ---------------------------------------------------------------------------
# Adapter declaration. There is no wheel to install: the production path is
# an injected external runtime, and the deterministic suite path is a pinned
# canned replay (registered below as an inferlock artifact).
# ---------------------------------------------------------------------------

ADAPTER_LIVE = "medsiglip-live"
ADAPTER_CANNED = "stdlib-canned"
ADAPTER = ADAPTER_CANNED  # deterministic default; production injects live

SEED = 20261209

# ---------------------------------------------------------------------------
# Licence posture as stated data. MedSigLIP weights are released under the
# HAI-DEF terms; the operator accepts those terms OUTSIDE this repo and pins
# the weights by sha256. Dependency-purity refusal, not licence refusal.
# ---------------------------------------------------------------------------

LICENCE = {
    "name": "HAI-DEF",
    "full_name": "Health AI Developer Foundations terms (Google)",
    "vendored": False,
    "redistribute": False,
    "vendored_refusal": (
        "dependency-purity, not licence — the operator accepts the "
        "HAI-DEF terms externally and pins the encoder by sha256; "
        "ADR-0005 pins stdlib-only packages, and a PyTorch/transformers "
        "runtime is never embedded"
    ),
    "weights_released": True,
    "weights_acceptance": "hai-def-terms-acceptance-external",
    "note": (
        "Google publishes MedSigLIP weights under the Health AI "
        "Developer Foundations terms; acceptance and download happen "
        "outside this repo. Adapter code here is Apache-2.0-clean "
        "stdlib Python."
    ),
}

REFUSED_DEPENDENCIES = {
    "torch": "PyTorch runtime refused — dependency purity, not licence",
    "transformers": (
        "Hugging Face transformers refused — dependency purity, not "
        "licence"
    ),
}

# ---------------------------------------------------------------------------
# Posture as data. Each False is a stated refusal with a named reason.
# ---------------------------------------------------------------------------

GENERATES = False
TRAINS_MODELS = False
FINE_TUNES = False

GENERATION_REFUSAL = (
    "generation refused — MedSigLIP is a contrastive image-text "
    "encoder: it embeds, it never generates pixels or prose "
    "(GENERATES=False)"
)
TRAINING_REFUSAL = (
    "pre-training refused — contrastive pre-training is outside this "
    "estate; the operator pins the released encoder "
    "(TRAINS_MODELS=False)"
)
FINETUNE_REFUSAL = (
    "fine-tuning refused — the protocol is frozen-only: a frozen "
    "encoder plus an operator-trained probe is the contract "
    "(FINE_TUNES=False)"
)
SAMPLING_REFUSAL = (
    "sampling refused — encoders do not sample: temperature belongs to "
    "generative decoders, and this port pins GENERATES=False"
)
DICOM_REFUSAL = (
    "dicom pixel input refused — DICOMPort never decodes pixels "
    "(ADR-0098): the operator renders upstream and submits rendered "
    "images"
)
CONFIDENCE_REFUSAL = (
    "confidence score refused — zero-shot scores are cosine similarity "
    "between image and label embeddings, never calibrated confidence "
    "(CONFIDENCE_SCORED=False); a screen ABOVE threshold is a draft "
    "pre-screen, never a probability of disease"
)
DIAGNOSIS_REFUSAL = (
    "zero-shot diagnosis refused — screening is a PRE-SCREEN: findings "
    "mint only through imgfinding's propose/ratify rail "
    "(ZERO_SHOT_IS_DIAGNOSIS=False)"
)

PRIVACY = {
    "raw_image_egress": False,
    "egress": "embeddings and sha256 digests only",
    "note": (
        "medical images are PHI — raw images never leave the facility "
        "tier; only embeddings and digests travel"
    ),
}

# ---------------------------------------------------------------------------
# Ablation evidence as data (insight: modality ablation). Vendor-claimed,
# UNVERIFIED in this estate — cited, never graduated.
# ---------------------------------------------------------------------------

ABLATION = {
    "image_only": 0.479,
    "text_only": 0.746,
    "multimodal": 0.738,
    "status": "vendor-claim-unverified",
    "graduate_requires": "estate-measurement",
    "note": (
        "text outscores image-only and multimodal on the vendor's "
        "benchmark — pinned as cited evidence; the estate recomputes "
        "before it believes"
    ),
}

# ---------------------------------------------------------------------------
# Modalities, tier and label sets as data. Modalities mirror imgfinding's
# closed registry — a screening on a modality imgfinding cannot mint a
# finding for is out of scope, stated.
# ---------------------------------------------------------------------------

MODALITIES = ("chest-xray", "derm", "fundus", "pathology")

TIERS = {
    "siglip-400m": {
        "params_m": 400,
        "rank": 1,
        "kind": "encoder",
        "modalities": list(MODALITIES),
        "role": "facility tier — single frozen 400M encoder, offline fit",
        "hardware": "single GPU or CPU-resident (facility, offline fit)",
        "evidence": "vendor-claimed zero-shot medical classification",
    },
}

TIER_ORDER = ("siglip-400m",)

LABEL_SETS = {
    "cxr-screen": {
        "modality": "chest-xray",
        "labels": ("consolidation", "pleural-effusion", "pneumothorax",
                   "no-finding"),
    },
    "derm-screen": {
        "modality": "derm",
        "labels": ("melanocytic-lesion", "no-finding"),
    },
}

# Screening threshold as data — below threshold the pre-screen is NEGATIVE,
# at-or-above it is POSITIVE, and the threshold itself is validated at the
# gate: zero never bites, one never passes, booleans/prose refuse. Exact
# threshold approves.
SCREEN_THRESHOLD = 0.5

# ---------------------------------------------------------------------------
# Task registry as data. Closed vocabularies: kind, modality, min_tier.
# ---------------------------------------------------------------------------

REGISTRY = {
    "cxr-zero-shot-screen": {
        "kind": "zero-shot-screen",
        "min_tier": "siglip-400m",
        "draft_only": True,
        "modality": "chest-xray",
        "label_set": "cxr-screen",
        "tier_reason": (
            "the single 400M encoder runs zero-shot chest X-ray "
            "screening on the facility tier"
        ),
    },
    "derm-zero-shot-screen": {
        "kind": "zero-shot-screen",
        "min_tier": "siglip-400m",
        "draft_only": True,
        "modality": "derm",
        "label_set": "derm-screen",
        "tier_reason": (
            "the same frozen encoder serves dermatology screening — "
            "one encoder, declared modalities"
        ),
    },
}

KINDS = ("zero-shot-screen",)

# Adoption census as data: imgfinding adopts the port for its prescreen
# report from the port's birth wave. Scope stated: medgemma emits findings
# through imgfinding, mjepa encodes audio/video embeddings — neither is a
# candidate for image zero-shot pre-screening.
ADOPTERS = ("packages/imgfinding",)
ADOPTED_FROM_BIRTH = "wave 49 (ADR-0113)"
ADOPTION_SCOPE = (
    "imgfinding prescreen_report is the estate's image-finding rail "
    "adopting zero-shot pre-screening; medgemma emits findings through "
    "imgfinding, mjepa encodes audio/video — census scope stated"
)


class SiglipError(Exception):
    """Generic port failure."""


class SiglipRefusal(SiglipError):
    """Stated refusal — always names its reason."""


def _canon(obj):
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


# ---------------------------------------------------------------------------
# Canned fixture: deterministic replay outputs pinned for the suite and the
# demo. Scores are canned cosine similarities — features, never verdicts.
# ---------------------------------------------------------------------------

CANNED_OUTPUTS = {
    "cxr-zero-shot-screen": {
        "draft": True,
        "modality": "chest-xray",
        "image_ref": "cxr-0117",
        "scores": [
            {"label": "consolidation", "similarity": 0.62},
            {"label": "pleural-effusion", "similarity": 0.21},
            {"label": "pneumothorax", "similarity": 0.11},
            {"label": "no-finding", "similarity": 0.30},
        ],
    },
    "derm-zero-shot-screen": {
        "draft": True,
        "modality": "derm",
        "image_ref": "derm-0042",
        "scores": [
            {"label": "melanocytic-lesion", "similarity": 0.34},
            {"label": "no-finding", "similarity": 0.55},
        ],
    },
}

CANNED_DIGEST = _canon(CANNED_OUTPUTS)

CANNED_ARTIFACT = {
    "model_id": "medsiglip-canned-fixture",
    "version": "1.0.0",
    "fmt": "ruleset",
    "sha256": CANNED_DIGEST,
    "size_bytes": len(
        json.dumps(CANNED_OUTPUTS, sort_keys=True, separators=(",", ":"))
    ),
    "licence_class": "compose-only",
    "evidence_ref": "canned replay fixture — deterministic suite mode (ADR-0113)",
}

# Expected live artifacts (operator pins sha256 at download — never
# vendored, never fabricated).
LIVE_MANIFEST = [
    {
        "model_id": "medsiglip-400m",
        "version": "1.0.0",
        "fmt": "pt",
        "tier": "siglip-400m",
        "licence_class": "hai-def",
    },
]


# ---------------------------------------------------------------------------
# Weights posture.
# ---------------------------------------------------------------------------

def weights_present(provider=None):
    """True only when the operator has pinned the encoder by sha256.
    provider is an injected mapping {model_id: sha256}; the suite
    environment has none — absence is a stated fact, not an error."""
    if provider is None:
        return False
    return bool(provider)


# ---------------------------------------------------------------------------
# Registry helpers and gates.
# ---------------------------------------------------------------------------

def get_task(name):
    if name not in REGISTRY:
        raise SiglipRefusal(
            "unknown task %r — refused: registry is closed data, not a "
            "code path; candidates: %s" % (name, sorted(REGISTRY))
        )
    return REGISTRY[name]


def check_tier(entry, tier):
    if tier not in TIERS:
        raise SiglipRefusal(
            "unknown tier %r — refused; candidates: %s"
            % (tier, list(TIER_ORDER))
        )
    if TIERS[tier]["rank"] < TIERS[entry["min_tier"]]["rank"]:
        raise SiglipRefusal(
            "tier policy refused: task requires %s — %s" % (
                entry["min_tier"], entry["tier_reason"]
            )
        )


def check_modality(entry, modality):
    """The input modality is declared, never sniffed. DICOM pixels refuse
    upstream (ADR-0098); unknown modalities refuse naming candidates; a
    mismatch refuses."""
    if modality == "dicom":
        raise SiglipRefusal(DICOM_REFUSAL)
    if modality not in MODALITIES:
        raise SiglipRefusal(
            "unknown modality %r — refused: closed registry %s"
            % (modality, list(MODALITIES))
        )
    if modality != entry["modality"]:
        raise SiglipRefusal(
            "modality mismatch refused: task is %s, input declared %s"
            % (entry["modality"], modality)
        )


def check_operation(input_obj):
    """Posture refusals as one gate: anything that is not 'screen'
    refuses and names its reason."""
    operation = input_obj.get("operation", "screen")
    if operation == "screen":
        return
    if operation == "generate":
        raise SiglipRefusal(GENERATION_REFUSAL)
    if operation == "train":
        raise SiglipRefusal(TRAINING_REFUSAL)
    if operation == "finetune":
        raise SiglipRefusal(FINETUNE_REFUSAL)
    raise SiglipRefusal(
        "unknown operation %r — refused: the only operation is screen"
        % operation
    )


def assert_threshold(threshold):
    """The screening threshold is data, validated at the gate: bool
    refuses (booleans are not numbers), non-number prose refuses, zero
    never bites, one never passes (degenerate screens are stated
    defects), and any in-between number approves."""
    if isinstance(threshold, bool) or not isinstance(threshold, (int, float)):
        raise SiglipRefusal(
            "threshold %r refused — a screen threshold is a number in "
            "(0, 1); booleans and prose are not thresholds" % threshold
        )
    if threshold <= 0:
        raise SiglipRefusal(
            "threshold %r refused — a zero threshold never bites: every "
            "image screens positive, which is decoration, not screening"
            % threshold
        )
    if threshold >= 1:
        raise SiglipRefusal(
            "threshold %r refused — a threshold at-or-above one never "
            "passes: every image screens negative, which is decoration, "
            "not screening" % threshold
        )
    return threshold


def screen_verdict(scores, threshold):
    """Compute the pre-screen verdict from canned similarities: the top
    non-no-finding label at-or-above the threshold screens POSITIVE
    (draft), otherwise NEGATIVE. Absence is not a value: an empty score
    list refuses; a missing similarity refuses."""
    assert_threshold(threshold)
    if not isinstance(scores, list) or not scores:
        raise SiglipRefusal(
            "empty scores refused — absence is not a value: a screen "
            "with no similarities states nothing"
        )
    best = None
    for entry in scores:
        if not isinstance(entry.get("similarity"), (int, float)) or \
                isinstance(entry.get("similarity"), bool):
            raise SiglipRefusal(
                "similarity %r refused — scores are numbers, never "
                "booleans or prose" % entry.get("similarity")
            )
        if entry["label"] == "no-finding":
            continue
        if best is None or entry["similarity"] > best["similarity"]:
            best = entry
    if best is None:
        return {"verdict": "negative", "reason": "no non-no-finding labels"}
    if best["similarity"] >= threshold:
        return {
            "verdict": "positive",
            "label": best["label"],
            "similarity": best["similarity"],
            "threshold": threshold,
            "draft": True,
            "not_a_diagnosis": True,
        }
    return {
        "verdict": "negative",
        "label": best["label"],
        "similarity": best["similarity"],
        "threshold": threshold,
    }


def register_artifacts(registry):
    """Register the canned fixture artifact. Live weights are registered
    by the operator at pinning time (sha256 pinned then); this port
    never fabricates their digests."""
    return registry.register(
        CANNED_ARTIFACT["model_id"],
        version=CANNED_ARTIFACT["version"],
        fmt=CANNED_ARTIFACT["fmt"],
        sha256=CANNED_ARTIFACT["sha256"],
        size_bytes=CANNED_ARTIFACT["size_bytes"],
        licence_class=CANNED_ARTIFACT["licence_class"],
        evidence_ref=CANNED_ARTIFACT["evidence_ref"],
    )


# ---------------------------------------------------------------------------
# Executors.
# ---------------------------------------------------------------------------

def canned_executor(contract, input_obj, artifact):
    """Deterministic replay: the suite/demonstration executor. Replays
    the pinned canned output for the requested task and computes the
    screen verdict through the pinned threshold — a live computation,
    never a replayed verdict. Unknown task refuses."""
    task = input_obj.get("task")
    if task not in CANNED_OUTPUTS:
        raise SiglipRefusal(
            "no canned output for task %r — refused: canned replay is a "
            "pinned fixture, not a trained encoder" % task
        )
    output = dict(CANNED_OUTPUTS[task])
    output["screen"] = screen_verdict(
        output["scores"],
        input_obj.get("threshold", SCREEN_THRESHOLD),
    )
    output["similarity_is_not_confidence"] = True
    return {
        "executor": ADAPTER_CANNED,
        "task": task,
        "output": output,
    }


def live_executor(provider=None, runtime=None):
    """Factory for the production executor. Two stated refusals, never a
    silent fallback:
    - weights absent: the operator accepts the HAI-DEF terms externally
      and pins the encoder by sha256.
    - runtime absent: live screening requires an injected external
      runtime adapter; this stdlib-only port never embeds one
      (ADR-0005).
    """
    def _exec(contract, input_obj, artifact):
        if not weights_present(provider):
            raise SiglipRefusal(
                "weights absent — refused: the operator accepts the "
                "HAI-DEF terms externally and pins the encoder by "
                "sha256 (no silent fallback to canned replay in a "
                "production run)"
            )
        if runtime is None:
            raise SiglipRefusal(
                "live runtime absent — refused: live screening requires "
                "an injected external runtime adapter; this port is "
                "stdlib-only and never embeds one (ADR-0005)"
            )
        expected = provider.get(artifact["model_id"])
        if expected != artifact["sha256"]:
            raise SiglipRefusal(
                "artifact digest mismatch for %r — refused: the checksum "
                "is the contract" % artifact["model_id"]
            )
        return runtime(contract, input_obj, artifact)
    return _exec


# ---------------------------------------------------------------------------
# run_task: validation + inferlock delegation. Every record carries the
# draft flag — screens are pre-screen features, never verdicts; writegate
# gates every commit (ADR-0062).
# ---------------------------------------------------------------------------

def run_task(
    task,
    input_obj,
    registry,
    *,
    tier="siglip-400m",
    contract=None,
    executor=None,
    executed_at,
    commit=False,
):
    if commit:
        raise SiglipRefusal(
            "commit refused — MedSigLIP outputs are DRAFT-only "
            "pre-screens: a named human reviewer through writegate "
            "gates every commit (ADR-0062); zero-shot is a pre-screen, "
            "never a diagnosis"
        )
    entry = get_task(task)
    check_tier(entry, tier)
    check_operation(input_obj)
    check_modality(entry, input_obj.get("modality", entry["modality"]))
    assert_threshold(input_obj.get("threshold", SCREEN_THRESHOLD))
    if contract is None:
        contract = InferenceContract(seed=SEED, temperature=0.0)
    if getattr(contract, "temperature", 0.0) > 0:
        raise SiglipRefusal(SAMPLING_REFUSAL)
    if executor is None:
        executor = canned_executor
    payload = dict(input_obj)
    payload["task"] = task
    record = _inferlock_run(
        registry,
        CANNED_ARTIFACT["model_id"],
        CANNED_ARTIFACT["version"],
        contract=contract,
        input_obj=payload,
        executor=executor,
        executed_at=executed_at,
    )
    return {
        "task": task,
        "tier": tier,
        "adapter": ADAPTER,
        "draft": True,
        "prescreen_not_diagnosis": True,
        "record": record,
        "output": record["output_sha256"],
    }


def rerun_and_verify(task, input_obj, registry, *, tier="siglip-400m",
                     executed_at, contract=None, executor=None):
    """Run twice under the same contract and name drift by layer."""
    first = run_task(task, input_obj, registry, tier=tier,
                     contract=contract, executor=executor,
                     executed_at=executed_at)
    second = run_task(task, input_obj, registry, tier=tier,
                      contract=contract, executor=executor,
                      executed_at=executed_at)
    verdict = verify_rerun(first["record"], second["record"])
    return {"first": first, "second": second, "verdict": verdict}


def confidence_score(entry):
    """Refusal entry-point: zero-shot similarity is never confidence."""
    raise SiglipRefusal(CONFIDENCE_REFUSAL)


def diagnosis(entry):
    """Refusal entry-point: zero-shot screening is never a diagnosis."""
    raise SiglipRefusal(DIAGNOSIS_REFUSAL)


# ---------------------------------------------------------------------------
# Census: everything the demo pins is computed here.
# ---------------------------------------------------------------------------

def census(provider=None):
    return {
        "adapter_live": ADAPTER_LIVE,
        "adapter_canned": ADAPTER_CANNED,
        "adapter_declared": ADAPTER,
        "version": __version__,
        "seed": SEED,
        "licence": {
            "name": LICENCE["name"],
            "vendored": LICENCE["vendored"],
            "weights_released": LICENCE["weights_released"],
            "weights_acceptance": LICENCE["weights_acceptance"],
        },
        "refused_dependencies": sorted(REFUSED_DEPENDENCIES),
        "weights_present": weights_present(provider),
        "posture": {
            "generates": GENERATES,
            "trains_models": TRAINS_MODELS,
            "fine_tunes": FINE_TUNES,
            "confidence_scored": False,
            "zero_shot_is_diagnosis": False,
            "unscreened_image_served": False,
            "weights_fabricated": False,
            "live_encoder_fetched": False,
            "threshold_hardcoded": False,
        },
        "privacy": {
            "raw_image_egress": PRIVACY["raw_image_egress"],
            "egress": PRIVACY["egress"],
        },
        "ablation": {
            "image_only": ABLATION["image_only"],
            "text_only": ABLATION["text_only"],
            "multimodal": ABLATION["multimodal"],
            "status": ABLATION["status"],
        },
        "modalities": list(MODALITIES),
        "modality_count": len(MODALITIES),
        "tiers": sorted(TIERS.keys()),
        "tier_count": len(TIERS),
        "label_sets": sorted(LABEL_SETS.keys()),
        "screen_threshold": SCREEN_THRESHOLD,
        "registry_entries": sorted(REGISTRY.keys()),
        "entry_count": len(REGISTRY),
        "all_draft_only": all(e["draft_only"] for e in REGISTRY.values()),
        "adopters": list(ADOPTERS),
        "adopter_count": len(ADOPTERS),
        "adopted_from_birth": ADOPTED_FROM_BIRTH,
        "adoption_scope": ADOPTION_SCOPE,
        "canned_artifact": {
            "model_id": CANNED_ARTIFACT["model_id"],
            "fmt": CANNED_ARTIFACT["fmt"],
            "sha256": CANNED_ARTIFACT["sha256"],
        },
        "live_manifest_count": len(LIVE_MANIFEST),
    }


__all__ = [
    "ADAPTER_LIVE", "ADAPTER_CANNED", "ADAPTER", "SEED",
    "LICENCE", "REFUSED_DEPENDENCIES",
    "GENERATES", "TRAINS_MODELS", "FINE_TUNES",
    "GENERATION_REFUSAL", "TRAINING_REFUSAL", "FINETUNE_REFUSAL",
    "SAMPLING_REFUSAL", "DICOM_REFUSAL",
    "CONFIDENCE_REFUSAL", "DIAGNOSIS_REFUSAL",
    "PRIVACY", "ABLATION",
    "MODALITIES", "TIERS", "TIER_ORDER", "LABEL_SETS", "SCREEN_THRESHOLD",
    "REGISTRY", "KINDS",
    "ADOPTERS", "ADOPTED_FROM_BIRTH", "ADOPTION_SCOPE",
    "SiglipError", "SiglipRefusal",
    "CANNED_OUTPUTS", "CANNED_DIGEST", "CANNED_ARTIFACT", "LIVE_MANIFEST",
    "weights_present", "get_task", "check_tier", "check_modality",
    "check_operation", "assert_threshold", "screen_verdict",
    "register_artifacts",
    "canned_executor", "live_executor", "run_task", "rerun_and_verify",
    "confidence_score", "diagnosis", "census",
]
