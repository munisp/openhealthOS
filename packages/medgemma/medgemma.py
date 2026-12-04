"""MedGemma external-inference port (ADR-0091).

MedGemma (Google Health, HAI-DEF family) is integrated as an EXTERNAL
inference artifact behind inferlock — never vendored, never embedded.

Doctrines honoured:
- ADR-0091 / license posture: model weights ship under the Health AI
  Developer Foundations (HAI-DEF) licence — a custom licence with a use
  policy, NOT Apache-2.0. Weights can therefore never be vendored or
  redistributed by this repository; the operator downloads them and
  accepts the use policy. The adapter code here is stdlib-only Python
  (ADR-0005) and carries no HAI-DEF material.
- ADR-0082 / inferlock: every inference runs through inferlock.run with
  a sha256-pinned artifact and a pinned contract; drift is named by
  layer; sampling is a stated amber verdict, never silently green.
- ADR-0062 / writegate: every output is DRAFT-only. Drafts never commit;
  a named human reviewer through writegate gates every commit.
- Tier policy is data, not code branches: mobile-4b (offline facility
  tier), hub-27b (ministry hub tier; EHR data appears only in the 27B
  multimodal training mixture), siglip-400m (encoder: zero-shot
  classification + similar-case retrieval). Agentic encounters are
  refused on 4B (AgentClinic evidence: 4B poorly suited to agentic tasks).
- Stated refusals: unknown task, tier violation, weights absent, bad
  digest — each names its reason. Never a silent fallback to canned
  replay in a production run.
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
# Adapter declaration. Unlike storageport/sketchport there is no wheel to
# install: the production path is an injected external runtime, and the
# deterministic suite path is a pinned canned replay (registered below as
# an inferlock artifact in the closed "ruleset" format class).
# ---------------------------------------------------------------------------

ADAPTER_LIVE = "medgemma-live"
ADAPTER_CANNED = "stdlib-canned"
ADAPTER = ADAPTER_CANNED  # deterministic default; production injects live

SEED = 20261205

# ---------------------------------------------------------------------------
# Licence posture as stated data. vendored is pinned False by the suite:
# HAI-DEF weights may never live in this repository or its artifacts.
# ---------------------------------------------------------------------------

LICENCE = {
    "name": "HAI-DEF",
    "full_name": "Health AI Developer Foundations licence",
    "vendored": False,
    "redistribute": False,
    "acceptance": "operator-download",
    "note": (
        "Custom licence with a use policy; weights are downloaded and "
        "accepted by the operator, pinned by sha256 in the artifact "
        "registry, and never vendored or redistributed by this repo. "
        "Adapter code here is Apache-2.0-clean stdlib Python."
    ),
}

# ---------------------------------------------------------------------------
# Tiers as data. rank orders capability; tier checks compare ranks.
# ---------------------------------------------------------------------------

TIERS = {
    "siglip-400m": {
        "params_m": 400,
        "rank": 1,
        "kind": "encoder",
        "modalities": ["image"],
        "role": "zero-shot classification + similar-case retrieval",
        "hardware": "CPU-class edge / mobile-adaptable",
    },
    "mobile-4b": {
        "params_b": 4,
        "rank": 2,
        "kind": "generative-multimodal",
        "modalities": ["text", "image"],
        "role": "offline facility tier — single GPU / mobile-class",
        "hardware": "single GPU (offline, low-resource fit)",
    },
    "hub-27b-text": {
        "params_b": 27,
        "rank": 3,
        "kind": "generative-text",
        "modalities": ["text"],
        "role": "ministry hub tier — text-only deep reasoning",
        "hardware": "single GPU (hub)",
    },
    "hub-27b": {
        "params_b": 27,
        "rank": 4,
        "kind": "generative-multimodal",
        "modalities": ["text", "image"],
        "role": "ministry hub tier — EHR/longitudinal multimodal",
        "hardware": "single GPU (hub)",
        "note": "EHR data appears only in the 27B multimodal mixture",
    },
}

TIER_ORDER = ("siglip-400m", "mobile-4b", "hub-27b-text", "hub-27b")

# ---------------------------------------------------------------------------
# Task registry as data. Every entry is draft-only; min_tier names the
# lowest tier the task may run on; tier_reason states WHY (evidence, not
# taste). Closed vocabularies: kind, min_tier.
# ---------------------------------------------------------------------------

REGISTRY = {
    "cxr-report-draft": {
        "kind": "generative",
        "min_tier": "mobile-4b",
        "draft_only": True,
        "modality": "image+text",
        "tier_reason": "CXR report drafting fits the 4B offline tier",
    },
    "ehr-summary-draft": {
        "kind": "generative",
        "min_tier": "hub-27b",
        "draft_only": True,
        "modality": "text",
        "tier_reason": (
            "EHR data appears only in the 27B multimodal training "
            "mixture — longitudinal EHR summarisation is hub-tier"
        ),
    },
    "derm-triage": {
        "kind": "classifier",
        "min_tier": "siglip-400m",
        "draft_only": True,
        "modality": "image",
        "tier_reason": "zero-shot classification is encoder-class (MedSigLIP)",
    },
    "similar-case-retrieval": {
        "kind": "retrieval",
        "min_tier": "siglip-400m",
        "draft_only": True,
        "modality": "image",
        "tier_reason": "embedding retrieval is encoder-class (MedSigLIP)",
    },
    "agentic-encounter": {
        "kind": "generative",
        "min_tier": "hub-27b",
        "draft_only": True,
        "modality": "text",
        "tier_reason": (
            "AgentClinic evidence: 4B is poorly suited to agentic "
            "tasks — multi-step encounters require the hub tier"
        ),
    },
}

KINDS = ("generative", "classifier", "retrieval")


class MedError(Exception):
    """Generic port failure."""


class MedRefusal(MedError):
    """Stated refusal — always names its reason."""


def _canon(obj):
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


# ---------------------------------------------------------------------------
# Canned fixture: deterministic replay outputs pinned for the suite and the
# demo. Registered with inferlock as a "ruleset"-format artifact (the
# closed FORMATS vocabulary has no "canned" class; a replay fixture is a
# ruleset by contract). The fixture digest is computed from the data, so
# any edit moves the pin and fails loudly.
# ---------------------------------------------------------------------------

CANNED_OUTPUTS = {
    "cxr-report-draft": {
        "draft": True,
        "modality": "image+text",
        "text": (
            "DRAFT — PA and lateral chest radiograph. Lungs are clear "
            "bilaterally; no focal consolidation, pleural effusion, or "
            "pneumothorax. Cardiomediastinal silhouette within normal "
            "limits. Impression: no acute cardiopulmonary abnormality. "
            "Awaiting named radiologist review."
        ),
    },
    "ehr-summary-draft": {
        "draft": True,
        "modality": "text",
        "text": (
            "DRAFT — Longitudinal summary: hypertension diagnosed "
            "2019-03 (on amlodipine 5mg daily, controlled); type-2 "
            "diabetes diagnosed 2021-08 (HbA1c 8.1% at diagnosis, "
            "7.2% most recent); no recorded adverse drug events. "
            "Two unresolved allergy flags pending reconciliation. "
            "Awaiting named clinician review."
        ),
    },
    "derm-triage": {
        "draft": True,
        "modality": "image",
        "labels": [
            {"label": "melanocytic nevus", "score": 0.44},
            {"label": "seborrhoeic keratosis", "score": 0.31},
            {"label": "melanoma", "score": 0.25},
        ],
    },
    "similar-case-retrieval": {
        "draft": True,
        "modality": "image",
        "matches": [
            {"case_id": "atlas-cxr-0113", "score": 0.91},
            {"case_id": "atlas-cxr-0477", "score": 0.87},
            {"case_id": "atlas-cxr-0902", "score": 0.82},
        ],
    },
    "agentic-encounter": {
        "draft": True,
        "modality": "text",
        "text": (
            "DRAFT — Simulated encounter: history-taking sequence "
            "completed; differential ranked (malaria, viral syndrome, "
            "UTI); two information gaps flagged for the attending "
            "clinician. Awaiting named clinician review."
        ),
    },
}

CANNED_DIGEST = _canon(CANNED_OUTPUTS)

CANNED_ARTIFACT = {
    "model_id": "medgemma-canned-fixture",
    "version": "1.0.0",
    "fmt": "ruleset",
    "sha256": CANNED_DIGEST,
    "size_bytes": len(
        json.dumps(CANNED_OUTPUTS, sort_keys=True, separators=(",", ":"))
    ),
    "licence_class": "compose-only",
    "evidence_ref": "canned replay fixture — deterministic suite mode (ADR-0091)",
}

# Expected live artifacts (operator pins sha256 at download — never vendored).
LIVE_MANIFEST = [
    {
        "model_id": "medgemma-4b-multimodal",
        "version": "1.0.0",
        "fmt": "gguf",
        "tier": "mobile-4b",
        "licence_class": "compose-only",
    },
    {
        "model_id": "medgemma-27b-multimodal",
        "version": "1.0.0",
        "fmt": "gguf",
        "tier": "hub-27b",
        "licence_class": "compose-only",
    },
    {
        "model_id": "medgemma-27b-text",
        "version": "1.0.0",
        "fmt": "gguf",
        "tier": "hub-27b-text",
        "licence_class": "compose-only",
    },
    {
        "model_id": "medsiglip-400m",
        "version": "1.0.0",
        "fmt": "tflite",
        "tier": "siglip-400m",
        "licence_class": "compose-only",
    },
]


# ---------------------------------------------------------------------------
# Weights posture.
# ---------------------------------------------------------------------------

def weights_present(provider=None):
    """True only when the operator has downloaded and accepted the HAI-DEF
    weights. provider is an injected mapping {model_id: sha256}; the suite
    environment has none — absence is a stated fact, not an error."""
    if provider is None:
        return False
    return bool(provider)


# ---------------------------------------------------------------------------
# Registry helpers.
# ---------------------------------------------------------------------------

def get_task(name):
    if name not in REGISTRY:
        raise MedRefusal(
            "unknown task %r — refused: registry is closed data, not a "
            "code path" % name
        )
    return REGISTRY[name]


def check_tier(entry, tier):
    if tier not in TIERS:
        raise MedRefusal("unknown tier %r — refused" % tier)
    if TIERS[tier]["rank"] < TIERS[entry["min_tier"]]["rank"]:
        raise MedRefusal(
            "tier policy refused: task requires %s — %s" % (
                entry["min_tier"], entry["tier_reason"]
            )
        )


def register_artifacts(registry):
    """Register the canned fixture artifact. Live weights are registered by
    the operator at download time (sha256 pinned then); this port never
    fabricates their digests."""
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
    """Deterministic replay: the suite/demonstration executor. Replays the
    pinned canned output for the requested task. Unknown task refuses —
    absence is not a value."""
    task = input_obj.get("task")
    if task not in CANNED_OUTPUTS:
        raise MedRefusal(
            "no canned output for task %r — refused: canned replay is a "
            "pinned fixture, not a generative model" % task
        )
    return {
        "executor": ADAPTER_CANNED,
        "task": task,
        "output": CANNED_OUTPUTS[task],
    }


def live_executor(provider=None, runtime=None):
    """Factory for the production executor. Two stated refusals, never a
    silent fallback:
    - weights absent: operator must download and accept HAI-DEF; weights
      are never vendored (licence posture).
    - runtime absent: live inference requires an injected external
      runtime adapter; this stdlib-only port never embeds one (ADR-0005).
    """
    def _exec(contract, input_obj, artifact):
        if not weights_present(provider):
            raise MedRefusal(
                "weights absent — refused: operator downloads and accepts "
                "the HAI-DEF use policy; weights are never vendored or "
                "redistributed by this repository (no silent fallback to "
                "canned replay in a production run)"
            )
        if runtime is None:
            raise MedRefusal(
                "live runtime absent — refused: live inference requires an "
                "injected external runtime adapter; this port is stdlib-only "
                "and never embeds one (ADR-0005)"
            )
        expected = provider.get(artifact["model_id"])
        if expected != artifact["sha256"]:
            raise MedRefusal(
                "artifact digest mismatch for %r — refused: the checksum "
                "is the contract" % artifact["model_id"]
            )
        return runtime(contract, input_obj, artifact)
    return _exec


# ---------------------------------------------------------------------------
# run_task: validation + inferlock delegation. Every record carries the
# draft flag — drafts never commit (writegate gates commits, ADR-0062).
# ---------------------------------------------------------------------------

def run_task(
    task,
    input_obj,
    registry,
    *,
    tier="mobile-4b",
    contract=None,
    executor=None,
    executed_at,
    commit=False,
):
    if commit:
        raise MedRefusal(
            "commit refused — MedGemma outputs are DRAFT-only: a named "
            "human reviewer through writegate gates every commit (ADR-0062)"
        )
    entry = get_task(task)
    check_tier(entry, tier)
    if contract is None:
        contract = InferenceContract(seed=SEED, temperature=0.0)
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
        "record": record,
        "output": record["output_sha256"],
    }


def rerun_and_verify(task, input_obj, registry, *, tier="mobile-4b",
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
            "acceptance": LICENCE["acceptance"],
        },
        "weights_present": weights_present(provider),
        "tiers": sorted(TIERS.keys()),
        "tier_count": len(TIERS),
        "registry_entries": sorted(REGISTRY.keys()),
        "entry_count": len(REGISTRY),
        "all_draft_only": all(e["draft_only"] for e in REGISTRY.values()),
        "canned_artifact": {
            "model_id": CANNED_ARTIFACT["model_id"],
            "fmt": CANNED_ARTIFACT["fmt"],
            "sha256": CANNED_ARTIFACT["sha256"],
        },
        "live_manifest_count": len(LIVE_MANIFEST),
    }


__all__ = [
    "ADAPTER_LIVE", "ADAPTER_CANNED", "ADAPTER", "SEED",
    "LICENCE", "TIERS", "TIER_ORDER", "REGISTRY", "KINDS",
    "MedError", "MedRefusal",
    "CANNED_OUTPUTS", "CANNED_DIGEST", "CANNED_ARTIFACT", "LIVE_MANIFEST",
    "weights_present", "get_task", "check_tier", "register_artifacts",
    "canned_executor", "live_executor", "run_task", "rerun_and_verify",
    "census",
]
