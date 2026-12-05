"""MJEPA external-encoder port (ADR-0100).

MJEPA (Meta FAIR, Multimodal Joint-Embedding Predictive Architecture) is
integrated as an EXTERNAL inference artifact behind inferlock — never
vendored, never embedded, never trained here.

Doctrines honoured:
- ADR-0100 / licence posture: the MJEPA training/evaluation code ships
  under the MIT licence — permissive, vendoring ALLOWED by licence — but
  this port still vendors nothing: the refusal is dependency purity, not
  licence (ADR-0005 pins stdlib-only packages; a PyTorch training stack
  would demand another amendment). Meta publishes training code, NOT
  pretrained checkpoints: the frozen encoder is an external artifact the
  operator trains or pins by sha256 in the artifact registry.
- ADR-0071 / inferlock: every embedding run goes through inferlock.run
  with a sha256-pinned artifact and a pinned contract; drift is named by
  layer. Encoders do not sample — a contract with temperature>0 is a
  stated REFUSAL, never an amber shrug (sampling belongs to generative
  decoders; GENERATES=False).
- ADR-0062 / writegate: every output is DRAFT-only features. Embeddings
  are features, never verdicts; drafts never commit; a named human
  reviewer through writegate gates every commit.
- ADR-0098 / estate coherence: MJEPA reads rendered media (spectrograms,
  video frames), never DICOM pixels — DICOMPort never decodes pixels, so
  a DICOM input refuses operator-renders-upstream, naming the ADR.
- Privacy as data: audio and video are biometric PHI. Raw media never
  leaves the facility tier; only embeddings and sha256 digests travel
  (PRIVACY block; k-floor rules apply to embedding stores, ADR-0083).
- Posture as data: GENERATES=False (joint-embedding prediction is not
  generation — no pixels, no waveforms are ever reconstructed),
  TRAINS_MODELS=False (pre-training needs AS2M/VM2M-scale data and a
  SLURM cluster — never in this estate), FINE_TUNES=False (frozen-only
  protocol; the frozen encoder + an operator-trained probe is the
  contract). Each refusal names its reason.
- Tier policy is data, not code branches: vitl-300m (facility tier),
  vitg-1b (hub tier — national-scale cross-modal retrieval; AS20K
  audio-video 45.44 mAP vs 42.90 on the 300M tier).
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "inferlock"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "vectorport"))

from inferlock import (  # noqa: E402
    ArtifactRegistry,
    InferenceContract,
    InferlockError,
    run as _inferlock_run,
    verify_rerun,
)
import vectorport  # noqa: E402

__version__ = "1.1.0"

# ---------------------------------------------------------------------------
# Adapter declaration. There is no wheel to install: the production path is
# an injected external runtime, and the deterministic suite path is a pinned
# canned replay (registered below as an inferlock artifact in the closed
# "ruleset" format class).
# ---------------------------------------------------------------------------

ADAPTER_LIVE = "mjepa-live"
ADAPTER_CANNED = "stdlib-canned"
ADAPTER = ADAPTER_CANNED  # deterministic default; production injects live

SEED = 20261206

# ---------------------------------------------------------------------------
# Licence posture as stated data. The code licence (MIT) is permissive —
# vendoring is allowed by licence and STILL refused by dependency purity.
# Pretrained weights are NOT published in the repository (as of
# 2026-12-06): the operator trains or pins the frozen encoder externally.
# ---------------------------------------------------------------------------

LICENCE = {
    "name": "MIT",
    "full_name": "MIT License (Meta Platforms, Inc. and affiliates)",
    "vendored": False,
    "redistribute": True,
    "vendored_refusal": (
        "dependency-purity, not licence — MIT permits vendoring; "
        "ADR-0005 pins stdlib-only packages, and the PyTorch training "
        "stack is never embedded"
    ),
    "weights_released": False,
    "weights_acceptance": "operator-trains-or-pins",
    "note": (
        "Meta publishes MJEPA training/evaluation code under MIT but no "
        "pretrained checkpoints; the frozen encoder is an external "
        "artifact the operator trains (AS2M/VM2M-scale, SLURM) or pins "
        "by sha256. Adapter code here is Apache-2.0-clean stdlib Python."
    ),
}

# ---------------------------------------------------------------------------
# Posture as data. Each False is a stated refusal with a named reason.
# ---------------------------------------------------------------------------

GENERATES = False
TRAINS_MODELS = False
FINE_TUNES = False

GENERATION_REFUSAL = (
    "generation refused — MJEPA is a joint-embedding predictive "
    "architecture, not a generative model: it predicts in embedding "
    "space and reconstructs neither pixels nor waveforms "
    "(GENERATES=False)"
)
TRAINING_REFUSAL = (
    "pre-training refused — MJEPA pre-training requires AS2M/VM2M-scale "
    "data and a SLURM cluster; this estate never trains "
    "(TRAINS_MODELS=False)"
)
FINETUNE_REFUSAL = (
    "fine-tuning refused — the protocol is frozen-only: a frozen encoder "
    "plus an operator-trained probe is the contract (FINE_TUNES=False)"
)
SAMPLING_REFUSAL = (
    "sampling refused — encoders do not sample: temperature belongs to "
    "generative decoders, and this port pins GENERATES=False; a "
    "temperature>0 contract is a defect, not an amber verdict"
)
DICOM_REFUSAL = (
    "dicom pixel input refused — DICOMPort never decodes pixels "
    "(ADR-0098): the operator renders upstream and submits rendered "
    "media (spectrograms, video frames)"
)

PRIVACY = {
    "raw_media_egress": False,
    "egress": "embeddings and sha256 digests only",
    "note": (
        "audio and video are biometric PHI — raw media never leaves the "
        "facility tier; only embeddings and digests travel, and k-floor "
        "rules apply to embedding stores (ADR-0083)"
    ),
}

# ---------------------------------------------------------------------------
# Modalities and tiers as data. rank orders capability; tier checks compare
# ranks. The single shared encoder serves all three modalities — that is
# the architecture's claim, pinned as data.
# ---------------------------------------------------------------------------

MODALITIES = ("audio", "video", "audio-video")

TIERS = {
    "vitl-300m": {
        "params_m": 300,
        "rank": 1,
        "kind": "encoder",
        "modalities": list(MODALITIES),
        "role": "facility tier — frozen encoder, single GPU",
        "hardware": "single GPU (facility, offline fit)",
        "evidence": "AS20K audio-video 42.90 mAP (ViT-L)",
    },
    "vitg-1b": {
        "params_b": 1,
        "rank": 2,
        "kind": "encoder",
        "modalities": list(MODALITIES),
        "role": "hub tier — strongest frozen representations",
        "hardware": "single GPU (hub)",
        "evidence": "AS20K audio-video 45.44 mAP (ViT-g + data scaling)",
    },
}

TIER_ORDER = ("vitl-300m", "vitg-1b")

# ---------------------------------------------------------------------------
# Task registry as data. Every entry is draft-only features; min_tier names
# the lowest tier the task may run on; tier_reason states WHY (evidence,
# not taste). Closed vocabularies: kind, modality, min_tier.
# ---------------------------------------------------------------------------

REGISTRY = {
    "cough-audio-screening": {
        "kind": "classifier-probe",
        "min_tier": "vitl-300m",
        "draft_only": True,
        "modality": "audio",
        "tier_reason": (
            "frozen audio features + attentive probe run on the 300M "
            "facility tier (ESC-50 96.8 acc frozen)"
        ),
    },
    "auscultation-embedding": {
        "kind": "embedding",
        "min_tier": "vitl-300m",
        "draft_only": True,
        "modality": "audio",
        "tier_reason": (
            "heart/lung sound embedding is an encoder-class feature "
            "extraction — facility tier"
        ),
    },
    "voice-triage-embedding": {
        "kind": "embedding",
        "min_tier": "vitl-300m",
        "draft_only": True,
        "modality": "audio",
        "tier_reason": (
            "complements the voicetriage lexicons with embedding "
            "features — encoder-class, facility tier"
        ),
    },
    "chw-video-embedding": {
        "kind": "embedding",
        "min_tier": "vitl-300m",
        "draft_only": True,
        "modality": "video",
        "tier_reason": (
            "CHW procedure/wound/gait clip embedding is encoder-class "
            "— facility tier"
        ),
    },
    "ministry-av-retrieval": {
        "kind": "retrieval",
        "min_tier": "vitg-1b",
        "draft_only": True,
        "modality": "audio-video",
        "tier_reason": (
            "national-scale cross-modal retrieval runs the 1B hub "
            "encoder — AS20K audio-video 45.44 mAP vs 42.90 on the "
            "300M tier; the hub tier carries the crown corpus"
        ),
    },
}

KINDS = ("classifier-probe", "embedding", "retrieval")


class JepaError(Exception):
    """Generic port failure."""


class JepaRefusal(JepaError):
    """Stated refusal — always names its reason."""


def _canon(obj):
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


# ---------------------------------------------------------------------------
# Canned fixture: deterministic replay outputs pinned for the suite and the
# demo. Registered with inferlock as a "ruleset"-format artifact. The
# fixture digest is computed from the data, so any edit moves the pin and
# fails loudly. Embeddings are 8-dimensional canned vectors — features,
# never verdicts.
# ---------------------------------------------------------------------------

CANNED_OUTPUTS = {
    "cough-audio-screening": {
        "draft": True,
        "modality": "audio",
        "embedding": [0.114, -0.302, 0.587, 0.041, -0.776, 0.229, 0.483,
                      -0.155],
        "probe": {
            "labels": [
                {"label": "wet-cough", "score": 0.61},
                {"label": "dry-cough", "score": 0.31},
                {"label": "no-cough", "score": 0.08},
            ],
            "probe_status": "operator-trained-probe-required",
        },
    },
    "auscultation-embedding": {
        "draft": True,
        "modality": "audio",
        "embedding": [-0.451, 0.208, 0.093, -0.664, 0.317, 0.542, -0.088,
                      0.731],
    },
    "voice-triage-embedding": {
        "draft": True,
        "modality": "audio",
        "embedding": [0.336, 0.619, -0.274, 0.158, -0.042, -0.583, 0.407,
                      0.291],
    },
    "chw-video-embedding": {
        "draft": True,
        "modality": "video",
        "embedding": [-0.127, 0.744, 0.362, -0.519, 0.086, 0.253, -0.691,
                      0.438],
    },
    "ministry-av-retrieval": {
        "draft": True,
        "modality": "audio-video",
        "retrieval_via": "vectorport:ministry-av-embeddings",
        "note": (
            "matches are COMPUTED through vectorport at execution time "
            "(ADR-0101) — never replayed from an inline canned list"
        ),
    },
}

# ---------------------------------------------------------------------------
# Retrieval adoption (ADR-0101, wave 37): ministry-av-retrieval is the
# FIRST adopter of the estate embedding index — from vectorport's birth.
# The canned rail derives the query embedding deterministically from the
# query reference (sha256-seeded fixture derivation, not a trained
# encoder) and ranks a pinned canned corpus through vectorport exact
# scan. A seam unadopted by its own estate is decoration.
# ---------------------------------------------------------------------------

RETRIEVAL_INDEX = {
    "engine": "vectorport",
    "engine_version": vectorport.__version__,
    "index": "ministry-av-embeddings",
    "dims": 8,
    "metric": "cosine",
    "k": 3,
    "adopted_from_birth": "wave 37 (ADR-0101)",
}


def _derive_canned_embedding(ref):
    """Deterministic fixture derivation: sha256 of the reference mapped
    to an 8-dim vector in [-1, 1). This is a pinned fixture, not a
    trained encoder — it exists so the canned rail exercises the REAL
    index instead of replaying inline matches."""
    digest = hashlib.sha256(
        ("mjepa-canned-query:" + str(ref)).encode("utf-8")).digest()
    return [(digest[i] / 255.0) * 2.0 - 1.0 for i in range(8)]


def _corpus_digest(content_id):
    return hashlib.sha256(
        ("mjepa-canned-corpus:" + content_id).encode("utf-8")).hexdigest()


CANNED_CORPUS = {
    "ministry-training-av": (
        {"content_id": "chw-training-av-0017",
         "vector": [0.412, -0.221, 0.638, 0.105, -0.553, 0.287, 0.190,
                    -0.074]},
        {"content_id": "chw-training-av-0102",
         "vector": [0.377, -0.264, 0.601, 0.142, -0.498, 0.311, 0.228,
                    -0.091]},
        {"content_id": "ministry-campaign-av-0009",
         "vector": [0.298, -0.183, 0.540, 0.087, -0.441, 0.246, 0.319,
                    -0.132]},
        {"content_id": "ministry-campaign-av-0021",
         "vector": [-0.512, 0.388, -0.094, 0.633, 0.217, -0.356, 0.101,
                    0.274]},
        {"content_id": "chw-training-av-0033",
         "vector": [-0.044, 0.519, -0.287, -0.401, 0.362, 0.048, -0.522,
                    0.309]},
    ),
}

CANNED_DIGEST = _canon(CANNED_OUTPUTS)

CANNED_ARTIFACT = {
    "model_id": "mjepa-canned-fixture",
    "version": "1.1.0",
    "fmt": "ruleset",
    "sha256": CANNED_DIGEST,
    "size_bytes": len(
        json.dumps(CANNED_OUTPUTS, sort_keys=True, separators=(",", ":"))
    ),
    "licence_class": "compose-only",
    "evidence_ref": "canned replay fixture — deterministic suite mode (ADR-0100)",
}

# Expected live artifacts (operator pins sha256 at training/download —
# never vendored, never fabricated).
LIVE_MANIFEST = [
    {
        "model_id": "mjepa-vitl-300m",
        "version": "1.0.0",
        "fmt": "pt",
        "tier": "vitl-300m",
        "licence_class": "compose-only",
    },
    {
        "model_id": "mjepa-vitg-1b",
        "version": "1.0.0",
        "fmt": "pt",
        "tier": "vitg-1b",
        "licence_class": "compose-only",
    },
]


# ---------------------------------------------------------------------------
# Weights posture.
# ---------------------------------------------------------------------------

def weights_present(provider=None):
    """True only when the operator has trained or pinned the frozen
    encoder. provider is an injected mapping {model_id: sha256}; the
    suite environment has none — absence is a stated fact, not an
    error."""
    if provider is None:
        return False
    return bool(provider)


# ---------------------------------------------------------------------------
# Registry helpers.
# ---------------------------------------------------------------------------

def get_task(name):
    if name not in REGISTRY:
        raise JepaRefusal(
            "unknown task %r — refused: registry is closed data, not a "
            "code path; candidates: %s" % (name, sorted(REGISTRY))
        )
    return REGISTRY[name]


def check_tier(entry, tier):
    if tier not in TIERS:
        raise JepaRefusal(
            "unknown tier %r — refused; candidates: %s"
            % (tier, list(TIER_ORDER))
        )
    if TIERS[tier]["rank"] < TIERS[entry["min_tier"]]["rank"]:
        raise JepaRefusal(
            "tier policy refused: task requires %s — %s" % (
                entry["min_tier"], entry["tier_reason"]
            )
        )


def check_modality(entry, modality):
    """The input modality is declared, never sniffed. DICOM pixels refuse
    upstream (ADR-0098); unknown modalities refuse naming candidates; a
    mismatch refuses — cross-modal prediction is a TRAINING objective,
    never an input contract."""
    if modality == "dicom":
        raise JepaRefusal(DICOM_REFUSAL)
    if modality not in MODALITIES:
        raise JepaRefusal(
            "unknown modality %r — refused: closed registry %s"
            % (modality, list(MODALITIES))
        )
    if modality != entry["modality"]:
        raise JepaRefusal(
            "modality mismatch refused: task is %s, input declared %s "
            "— cross-modal prediction is a training objective, not an "
            "input contract" % (entry["modality"], modality)
        )


def check_operation(input_obj):
    """Posture refusals as one gate: anything that is not 'embed' refuses
    and names its reason."""
    operation = input_obj.get("operation", "embed")
    if operation == "embed":
        return
    if operation == "generate":
        raise JepaRefusal(GENERATION_REFUSAL)
    if operation == "train":
        raise JepaRefusal(TRAINING_REFUSAL)
    if operation == "finetune":
        raise JepaRefusal(FINETUNE_REFUSAL)
    raise JepaRefusal(
        "unknown operation %r — refused: the only operation is embed"
        % operation
    )


def register_artifacts(registry):
    """Register the canned fixture artifact. Live weights are registered
    by the operator at training/pinning time (sha256 pinned then); this
    port never fabricates their digests."""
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
    the pinned canned output for the requested task — except retrieval,
    whose matches are COMPUTED through vectorport (ADR-0101): the query
    embedding is a deterministic fixture derivation and the corpus is
    pinned data, so the rail is still byte-deterministic. Unknown task
    refuses — absence is not a value."""
    task = input_obj.get("task")
    if task not in CANNED_OUTPUTS:
        raise JepaRefusal(
            "no canned output for task %r — refused: canned replay is a "
            "pinned fixture, not a trained encoder" % task
        )
    if REGISTRY[task]["kind"] == "retrieval":
        corpus_name = input_obj.get("corpus", "ministry-training-av")
        if corpus_name not in CANNED_CORPUS:
            raise JepaRefusal(
                "unknown canned corpus %r — refused: closed fixture "
                "data; candidates: %s"
                % (corpus_name, sorted(CANNED_CORPUS))
            )
        query_vector = _derive_canned_embedding(
            input_obj.get("query_ref", task))
        index = vectorport.make_from_registry(RETRIEVAL_INDEX["index"])
        for entry in CANNED_CORPUS[corpus_name]:
            vectorport.add(index, entry["content_id"], entry["vector"],
                           _corpus_digest(entry["content_id"]))
        result = vectorport.query(index, query_vector,
                                  k=RETRIEVAL_INDEX["k"])
        return {
            "executor": ADAPTER_CANNED,
            "task": task,
            "output": {
                "draft": True,
                "modality": CANNED_OUTPUTS[task]["modality"],
                "index": RETRIEVAL_INDEX["index"],
                "index_engine": vectorport.ADAPTER,
                "metric": result["metric"],
                "corpus": corpus_name,
                "corpus_size": result["population"],
                "returned": result["returned"],
                "truncated": result["truncated"],
                "matches": result["matches"],
            },
        }
    return {
        "executor": ADAPTER_CANNED,
        "task": task,
        "output": CANNED_OUTPUTS[task],
    }


def live_executor(provider=None, runtime=None):
    """Factory for the production executor. Two stated refusals, never a
    silent fallback:
    - weights absent: Meta publishes training code, NOT checkpoints; the
      operator trains (AS2M/VM2M-scale, SLURM) or pins the frozen
      encoder by sha256.
    - runtime absent: live embedding requires an injected external
      runtime adapter; this stdlib-only port never embeds one
      (ADR-0005).
    """
    def _exec(contract, input_obj, artifact):
        if not weights_present(provider):
            raise JepaRefusal(
                "weights absent — refused: the MJEPA repository publishes "
                "MIT training code but no pretrained checkpoints; the "
                "operator trains or pins the frozen encoder (no silent "
                "fallback to canned replay in a production run)"
            )
        if runtime is None:
            raise JepaRefusal(
                "live runtime absent — refused: live embedding requires "
                "an injected external runtime adapter; this port is "
                "stdlib-only and never embeds one (ADR-0005)"
            )
        expected = provider.get(artifact["model_id"])
        if expected != artifact["sha256"]:
            raise JepaRefusal(
                "artifact digest mismatch for %r — refused: the checksum "
                "is the contract" % artifact["model_id"]
            )
        return runtime(contract, input_obj, artifact)
    return _exec


# ---------------------------------------------------------------------------
# run_task: validation + inferlock delegation. Every record carries the
# draft flag — embeddings are features, never verdicts; writegate gates
# every commit (ADR-0062).
# ---------------------------------------------------------------------------

def run_task(
    task,
    input_obj,
    registry,
    *,
    tier="vitl-300m",
    contract=None,
    executor=None,
    executed_at,
    commit=False,
):
    if commit:
        raise JepaRefusal(
            "commit refused — MJEPA outputs are DRAFT-only features: a "
            "named human reviewer through writegate gates every commit "
            "(ADR-0062); embeddings are features, never verdicts"
        )
    entry = get_task(task)
    check_tier(entry, tier)
    check_operation(input_obj)
    check_modality(entry, input_obj.get("modality", entry["modality"]))
    if contract is None:
        contract = InferenceContract(seed=SEED, temperature=0.0)
    if getattr(contract, "temperature", 0.0) > 0:
        raise JepaRefusal(SAMPLING_REFUSAL)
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
        "features_not_verdicts": True,
        "record": record,
        "output": record["output_sha256"],
    }


def rerun_and_verify(task, input_obj, registry, *, tier="vitl-300m",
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
            "redistribute": LICENCE["redistribute"],
            "weights_released": LICENCE["weights_released"],
            "weights_acceptance": LICENCE["weights_acceptance"],
        },
        "weights_present": weights_present(provider),
        "posture": {
            "generates": GENERATES,
            "trains_models": TRAINS_MODELS,
            "fine_tunes": FINE_TUNES,
        },
        "privacy": {
            "raw_media_egress": PRIVACY["raw_media_egress"],
            "egress": PRIVACY["egress"],
        },
        "modalities": list(MODALITIES),
        "modality_count": len(MODALITIES),
        "tiers": sorted(TIERS.keys()),
        "tier_count": len(TIERS),
        "registry_entries": sorted(REGISTRY.keys()),
        "entry_count": len(REGISTRY),
        "all_draft_only": all(e["draft_only"] for e in REGISTRY.values()),
        "retrieval_index": {
            "engine": RETRIEVAL_INDEX["engine"],
            "engine_version": RETRIEVAL_INDEX["engine_version"],
            "index": RETRIEVAL_INDEX["index"],
            "metric": RETRIEVAL_INDEX["metric"],
            "adopted_from_birth": RETRIEVAL_INDEX["adopted_from_birth"],
        },
        "canned_artifact": {
            "model_id": CANNED_ARTIFACT["model_id"],
            "fmt": CANNED_ARTIFACT["fmt"],
            "sha256": CANNED_ARTIFACT["sha256"],
        },
        "live_manifest_count": len(LIVE_MANIFEST),
    }


__all__ = [
    "ADAPTER_LIVE", "ADAPTER_CANNED", "ADAPTER", "SEED",
    "LICENCE", "GENERATES", "TRAINS_MODELS", "FINE_TUNES",
    "GENERATION_REFUSAL", "TRAINING_REFUSAL", "FINETUNE_REFUSAL",
    "SAMPLING_REFUSAL", "DICOM_REFUSAL", "PRIVACY",
    "MODALITIES", "TIERS", "TIER_ORDER", "REGISTRY", "KINDS",
    "JepaError", "JepaRefusal",
    "CANNED_OUTPUTS", "CANNED_DIGEST", "CANNED_ARTIFACT", "LIVE_MANIFEST",
    "RETRIEVAL_INDEX", "CANNED_CORPUS",
    "weights_present", "get_task", "check_tier", "check_modality",
    "check_operation", "register_artifacts",
    "canned_executor", "live_executor", "run_task", "rerun_and_verify",
    "census",
]
