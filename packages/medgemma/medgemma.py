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
- ADR-0071 / inferlock: every inference runs through inferlock.run with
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
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "groundcite"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "derive"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "imgfinding"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "mcptools"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "cdshooks"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "charteval"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "termgate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "devicegate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "disclosuregate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "reviewgate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "challengegate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "toxgate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "dosegate"))

from inferlock import (  # noqa: E402
    ArtifactRegistry,
    InferenceContract,
    InferlockError,
    run as _inferlock_run,
    verify_rerun,
)
import groundcite  # noqa: E402
import derive  # noqa: E402
import imgfinding  # noqa: E402
import mcptools  # noqa: E402
import cdshooks  # noqa: E402
import charteval  # noqa: E402
import termgate  # noqa: E402
import devicegate  # noqa: E402
import disclosuregate  # noqa: E402
import reviewgate  # noqa: E402
import challengegate  # noqa: E402
import toxgate  # noqa: E402
import dosegate  # noqa: E402

__version__ = "2.4.0"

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
    "grounded-guideline-qa": {
        "kind": "generative",
        "min_tier": "mobile-4b",
        "draft_only": True,
        "modality": "text",
        "tier_reason": (
            "MedGemma 2 (2026-12-03): E4B is trained for grounded QA "
            "that cites supplied references (+11% relative grounding "
            "over Gemma 4) and runs on-device — citation-grounded "
            "answers fit the offline facility tier"
        ),
    },
    "clinical-score-draft": {
        "kind": "generative",
        "min_tier": "mobile-4b",
        "draft_only": True,
        "modality": "text",
        "tier_reason": (
            "MedGemma 2 (2026-12-03) generates Python to compute "
            "clinical scores (MedCalc-style); the estate's answer is "
            "that generated code PROPOSES and the ratified derive "
            "registry COMPUTES — score drafting fits the offline "
            "facility tier"
        ),
    },
    "image-finding-draft": {
        "kind": "classifier",
        "min_tier": "mobile-4b",
        "draft_only": True,
        "modality": "image",
        "tier_reason": (
            "MedGemma 2 (2026-12-03) is multimodal — chest-xray, "
            "fundus, derm, pathology findings; the estate's answer is "
            "that a finding is a DRAFT coded observation bound "
            "byte-exactly to its source image through imgfinding — "
            "finding drafting fits the offline facility tier"
        ),
    },
    "tool-call-draft": {
        "kind": "generative",
        "min_tier": "mobile-4b",
        "draft_only": True,
        "modality": "text",
        "tier_reason": (
            "MedGemma 2 (2026-12-03) ships native tool calling; the "
            "estate's answer is that generated tool calls PROPOSE and "
            "the governed mcptools registry GATES — deny by default, "
            "write tools pend to a human — tool-call drafting fits "
            "the offline facility tier"
        ),
    },
    "cds-suggestion-draft": {
        "kind": "generative",
        "min_tier": "hub-27b",
        "draft_only": True,
        "modality": "text",
        "tier_reason": (
            "MedGemma 2 26B MoE (2026-12-03) is the hub tier for "
            "multi-step clinical reasoning; the estate's answer is "
            "that generated reasoning PROPOSES suggestions and the "
            "ratified cdshooks registry SERVES them — cards are "
            "evidence-bearing proposals, never auto-executed orders; "
            "AgentClinic evidence: 4B is poorly suited to multi-step "
            "reasoning — the hub tier only"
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
    # Metadata + pointer only: the grounded answer's citations are
    # VERIFIED through groundcite at execution time (ADR-0102) — the
    # executor returns the computed verification report, not a replayed
    # verdict. See the grounded branch of canned_executor.
    "grounded-guideline-qa": {
        "draft": True,
        "modality": "text",
        "grounding_via": "groundcite:ministry-guidelines-v1",
        "note": (
            "citations are VERIFIED through groundcite at execution "
            "time (ADR-0102) — fabricated citations refuse, ungrounded "
            "claims are named, coverage is an honest fraction"
        ),
    },
    # Metadata + pointer only: the score is COMPUTED through the
    # ratified derive registry at execution time (ADR-0103) — generated
    # code proposes, the registry computes. See the clinical-score
    # branch of canned_executor.
    "clinical-score-draft": {
        "draft": True,
        "modality": "text",
        "derivation_via": "derive:sofa@1.0.0",
        "note": (
            "the score is COMPUTED through the ratified derive "
            "registry at execution time (ADR-0103) — no generated "
            "snippet ever computes a clinical number"
        ),
    },
    # Metadata + pointer only: the findings are PROPOSED and BOUND
    # through imgfinding at execution time (ADR-0104) — the image is
    # the evidence, the finding is a proposal. See the image-finding
    # branch of canned_executor.
    "image-finding-draft": {
        "draft": True,
        "modality": "image",
        "binding_via": "imgfinding:cxr-ministry-v1",
        "note": (
            "findings are PROPOSED and BOUND through imgfinding at "
            "execution time (ADR-0104) — a finding unbound to evidence "
            "is not a finding"
        ),
    },
    # Metadata + pointer only: the tool calls are PROPOSED and GATED
    # through mcptools at execution time (ADR-0105) — deny by default,
    # write tools pend to a human. See the tool-call branch of
    # canned_executor.
    "tool-call-draft": {
        "draft": True,
        "modality": "text",
        "toolcalls_via": "mcptools:facility-tools-v1",
        "note": (
            "tool calls are PROPOSED and GATED through mcptools at "
            "execution time (ADR-0105) — an unknown tool is denied, a "
            "write tool pends, and every outcome is hash-chained"
        ),
    },
    # Metadata + pointer only: the CDS suggestion is PROPOSED and
    # SERVED through cdshooks at execution time (ADR-0106) — cards are
    # evidence-bearing proposals, never auto-executed orders. See the
    # cds-suggestion branch of canned_executor.
    "cds-suggestion-draft": {
        "draft": True,
        "modality": "text",
        "cds_via": "cdshooks:news2-early-warning",
        "note": (
            "suggestions are PROPOSED and SERVED through cdshooks at "
            "execution time (ADR-0106) — a card carries summary, "
            "indicator, and source; unratified service never runs, "
            "prefetch is a contract, no card auto-executes"
        ),
    },
}

CANNED_DIGEST = _canon(CANNED_OUTPUTS)

CANNED_ARTIFACT = {
    "model_id": "medgemma-canned-fixture",
    "version": "2.0.0",
    "fmt": "ruleset",
    "sha256": CANNED_DIGEST,
    "size_bytes": len(
        json.dumps(CANNED_OUTPUTS, sort_keys=True, separators=(",", ":"))
    ),
    "licence_class": "compose-only",
    "evidence_ref": "canned replay fixture — deterministic suite mode (ADR-0091)",
}

# ---------------------------------------------------------------------------
# Grounded citation (wave 38, ADR-0102). MedGemma 2 (released 2026-12-03)
# made "shows its sources" the headline capability: answers anchor in
# SUPPLIED references and cite passages so clinicians can verify. The
# estate's answer to "can you trust it?" is a verification rail:
# groundcite recomputes every cited span from the pinned source bytes —
# a fabricated citation refuses, an uncited claim is NAMED ungrounded,
# coverage is an honest fraction, and no trust score is ever minted.
# medgemma is groundcite's FIRST adopter — from groundcite's birth.
# ---------------------------------------------------------------------------

GROUNDING = {
    "engine": "groundcite",
    "engine_version": groundcite.__version__,
    "pattern": "medgemma-2-grounded-qa (2026-12-03)",
    "reference_set": "ministry-guidelines-v1",
    "fetches_references": groundcite.FETCHES_REFERENCES,
    "evidence_paraphrased": groundcite.EVIDENCE_PARAPHRASED,
    "generates_confidence": groundcite.GENERATES_CONFIDENCE,
    "adopted_from_birth": "wave 38 (ADR-0102)",
}

# Pinned canned guideline corpus: three ministry guideline passages as
# declared groundcite sources. Deterministic fixture data — the same
# declared set rebuilds byte-identical (set_digest).
CANNED_GUIDELINE_SETS = {
    "ministry-guidelines-v1": [
        (
            "ng-malaria-guideline-2024",
            "National Malaria Treatment Guideline (2024)",
            "Federal Ministry of Health",
            "Artemether-lumefantrine is the first-line treatment for "
            "uncomplicated Plasmodium falciparum malaria in adults and "
            "children weighing 5 kg or more. Parenteral artesunate is "
            "the treatment of choice for severe malaria.",
        ),
        (
            "ministry-htn-protocol-2025",
            "Hypertension Management Protocol (2025)",
            "State Ministry of Health",
            "Amlodipine 5 mg once daily is the recommended first-line "
            "agent for newly diagnosed essential hypertension in adults "
            "without compelling indications.",
        ),
        (
            "dm-footcare-2023",
            "Diabetes Foot Care Guideline (2023)",
            "Federal Ministry of Health",
            "All adults with type 2 diabetes should receive a "
            "comprehensive foot examination at least annually to screen "
            "for peripheral neuropathy and peripheral arterial disease.",
        ),
    ],
}

# The canned grounded answer: three claims. Two cite byte-exact spans of
# the pinned guidelines (spans derived deterministically at load time);
# the third is deliberately UNCITED — the honest-coverage drill: it is
# named ungrounded, never hidden.


def _span(text, phrase):
    start = text.index(phrase)
    return start, start + len(phrase)


def _canned_grounded_answer():
    sources = {
        sid: groundcite.make_source(sid, text, title=title,
                                    publisher=publisher)
        for sid, title, publisher, text in
        CANNED_GUIDELINE_SETS["ministry-guidelines-v1"]
    }
    malaria = sources["ng-malaria-guideline-2024"]
    htn = sources["ministry-htn-protocol-2025"]
    s1, e1 = _span(malaria["text"],
                   "first-line treatment for uncomplicated "
                   "Plasmodium falciparum malaria")
    s2, e2 = _span(htn["text"],
                   "recommended first-line agent for newly diagnosed "
                   "essential hypertension")
    return {
        "question": (
            "What are the first-line treatments for uncomplicated "
            "malaria and essential hypertension, and what vaccinations "
            "should adults with diabetes receive?"
        ),
        "claims": [
            {"id": "claim-1",
             "text": (
                 "First-line therapy for uncomplicated falciparum "
                 "malaria is artemether-lumefantrine."
             ),
             "citations": [groundcite.make_citation(
                 malaria, "claim-1", s1, e1)]},
            {"id": "claim-2",
             "text": (
                 "Amlodipine 5 mg once daily is first-line for "
                 "essential hypertension."
             ),
             "citations": [groundcite.make_citation(
                 htn, "claim-2", s2, e2)]},
            {"id": "claim-3",
             "text": (
                 "Adults with diabetes should receive a pneumococcal "
                 "vaccination every five years."
             ),
             "citations": []},
        ],
    }


# ---------------------------------------------------------------------------
# Clinical-score derivation (wave 39, ADR-0103). MedGemma 2's other
# headline capability is generating Python code to compute clinical
# scores (MedCalc-style). The estate's answer: generated code PROPOSES,
# the ratified derive registry COMPUTES. A drafted score answer carries
# the spec fingerprint, the components, and the declared grain — never a
# bare number from a generated snippet. medgemma is derive's FIRST
# adopter — from the rail's demo wave.
# ---------------------------------------------------------------------------

DERIVATION = {
    "engine": "derive",
    "engine_version": derive.VERSION,
    "pattern": "medcalc-code-proposes-registry-computes (2026-12-03)",
    "score": "sofa@1.0.0",
    "generated_code_computes": False,
    "unratified_computes": False,
    "adopted_from_birth": "wave 39 (ADR-0103)",
}

# Pinned canned patient fixture for the score draft. Deterministic
# fixture data: the same inputs compute the same SOFA through the
# ratified registry every time — the checksum is the contract.
SCORE_FIXTURE = {
    "stay_ref": "icu-stay-0117",
    "inputs": {
        "pao2": 180, "fio2": 0.5, "on_vent": True,
        "platelets": 88, "bilirubin": 3.4,
        "map": 62, "gcs": 12, "creatinine": 2.9,
    },
}


def _derive_registry():
    """A fresh registry with the built-in specs ratified four-eyes:
    proposer and approver are different hands, always."""
    reg = derive.DerivationRegistry()
    derive.load_builtins(reg, proposer="dr-amina")
    for spec in derive.BUILTIN_SPECS:
        reg.ratify(spec["name"], spec["version"], approver="dr-bello")
    return reg


def _canned_score_answer():
    reg = _derive_registry()
    result = reg.compute("sofa", dict(SCORE_FIXTURE["inputs"]))
    return result


# ---------------------------------------------------------------------------
# Image-finding evidence (wave 40, ADR-0104). MedGemma 2's multimodal
# headline is interpreting medical images — chest X-rays, fundus, derm,
# pathology — and emitting findings. The estate's answer: an image
# finding is a DRAFT coded observation bound byte-exactly to its source
# image — the image is the evidence, the finding is a proposal, and a
# finding unbound to evidence is not a finding. medgemma is
# imgfinding's FIRST adopter — from the rail's birth wave.
# ---------------------------------------------------------------------------

IMGEVIDENCE = {
    "engine": "imgfinding",
    "engine_version": imgfinding.__version__,
    "pattern": "medgemma-2-multimodal-findings (2026-12-03)",
    "source_set": "cxr-ministry-v1",
    "draft_is_diagnosis": imgfinding.DRAFT_IS_DIAGNOSIS,
    "confidence_scored": imgfinding.CONFIDENCE_SCORED,
    "unbound_finding": imgfinding.UNBOUND_FINDING,
    "adopted_from_birth": "wave 40 (ADR-0104)",
}


def _canned_image_bytes(image_ref):
    """Deterministic canned source-image bytes. The same reference
    rebuilds the same bytes every time — the checksum is the contract.
    These are fixture bytes, never real pixels; the rail binds them
    exactly as it binds real evidence."""
    return hashlib.sha256(
        ("imgfinding-canned:%s" % image_ref).encode("utf-8")
    ).digest() * 4


# Pinned canned imaging fixture: one chest X-ray with two findings
# (right-sided consolidation and right-sided pleural effusion).
# Deterministic fixture data — the same declared set rebuilds
# byte-identical.
IMAGE_FIXTURE = {
    "source_set": "cxr-ministry-v1",
    "image_ref": "cxr-0117",
    "modality": "chest-xray",
    "captured_at": "2026-12-01T08:14:00Z",
    "facility": "lagos-unth-001",
    "findings": [
        {"code": "cxr-consolidation", "laterality": "right"},
        {"code": "cxr-pleural-effusion", "laterality": "right"},
    ],
}


def _canned_image_answer():
    """Propose, ratify four-eyes, and bind the fixture findings THROUGH
    imgfinding at execution time. The proposer is the drafting model's
    operator surrogate; a different hand ratifies."""
    data = _canned_image_bytes(IMAGE_FIXTURE["image_ref"])
    source = imgfinding.make_source_image(
        IMAGE_FIXTURE["image_ref"], data,
        modality=IMAGE_FIXTURE["modality"])
    findings = []
    for spec in IMAGE_FIXTURE["findings"]:
        proposed = imgfinding.propose_finding(
            source, spec["code"],
            proposer="dr-amina", laterality=spec["laterality"])
        ratified = imgfinding.ratify_finding(
            proposed, approver="dr-bello")
        imgfinding.verify_binding(ratified, data)
        findings.append(ratified)
    export = imgfinding.export_findings(findings)
    return {
        "image_ref": IMAGE_FIXTURE["image_ref"],
        "source_sha256": source["sha256"],
        "modality": source["modality"],
        "byte_len": source["byte_len"],
        "captured_at": IMAGE_FIXTURE["captured_at"],
        "facility": IMAGE_FIXTURE["facility"],
        "findings": export["findings"],
        "findings_count": export["count"],
        "all_ratified": True,
        "bindings_verified": len(findings),
    }


# ---------------------------------------------------------------------------
# Native tool calling (wave 41, ADR-0105). MedGemma 2's other headline
# capability is native tool calling (E4B on-device, 26B MoE at the hub).
# The estate's answer: generated tool calls PROPOSE, the governed
# mcptools registry GATES — deny by default, read tools serve, write
# tools pend to a human, and every outcome is hash-chained. medgemma is
# mcptools' FIRST LLM adopter — from the rail's demo wave.
# ---------------------------------------------------------------------------

TOOLCALLS = {
    "engine": "mcptools",
    "engine_version": mcptools.VERSION,
    "pattern": "medgemma-2-native-tool-calling (2026-12-03)",
    "registry": "facility-tools-v1",
    "unknown_tool_served": False,
    "write_executes": False,
    "unaudited_outcome": False,
    "adopted_from_birth": "wave 41 (ADR-0105)",
}

# Pinned canned tool-call fixture: three proposed calls against the
# facility-tools-v1 registry — two reads (serve) and one write
# (pends). Deterministic fixture data: the same declared registry
# rebuilds byte-identical outcomes.
TOOL_FIXTURE = {
    "registry": "facility-tools-v1",
    "actor": "medgemma-draft",
    "calls": [
        {"name": "fhir-patient-read",
         "args": {"patient_ref": "p-0042"}},
        {"name": "bed-census-read",
         "args": {"ward": "ward-b"}},
        {"name": "fhir-observation-write",
         "args": {"patient_ref": "p-0042", "code": "heart-rate",
                  "value": "112"}},
    ],
}


def _tool_registry():
    """The facility-tools-v1 registry: two read tools with deterministic
    canned results and one write tool whose function is NEVER executed
    — writes pend to a human. Deny by default: only the fixture actor
    is allowlisted."""
    reg = mcptools.ToolRegistry(actors=(TOOL_FIXTURE["actor"],))
    reg.register(
        "fhir-patient-read",
        description="Read a pinned patient summary from the facility "
                    "store",
        risk="read", required_args=("patient_ref",),
        fn=lambda args: {
            "patient_ref": args["patient_ref"],
            "name": "Amina O.",
            "age_years": 47,
            "conditions": ["hypertension"],
        })
    reg.register(
        "bed-census-read",
        description="Read the pinned bed census for a ward",
        risk="read", required_args=("ward",),
        fn=lambda args: {
            "ward": args["ward"],
            "beds": 24,
            "occupied": 19,
            "available": 5,
        })
    reg.register(
        "fhir-observation-write",
        description="Propose an observation write (pends to a human "
                    "reviewer)",
        risk="write",
        required_args=("patient_ref", "code", "value"),
        fn=lambda args: {"NEVER": "executed"})
    return reg


def _canned_toolcall_answer():
    """Propose the fixture's tool calls THROUGH the governed registry:
    reads serve, the write pends, and the audit chain verifies. The
    write tool's function is never executed — machines propose, people
    commit."""
    reg = _tool_registry()
    outcomes = []
    for call in TOOL_FIXTURE["calls"]:
        outcome = reg.call(call["name"], actor=TOOL_FIXTURE["actor"],
                           args=dict(call["args"]))
        outcomes.append({"name": call["name"], "args": call["args"],
                         "status": outcome["status"],
                         "outcome": outcome})
    served = sum(1 for o in outcomes if o["status"] == "ok")
    pending = sum(1 for o in outcomes if o["status"] == "pending")
    return {
        "registry": TOOL_FIXTURE["registry"],
        "actor": TOOL_FIXTURE["actor"],
        "calls": outcomes,
        "reads_served": served,
        "writes_pending": pending,
        "audit_verified": reg.verify_audit(),
        "outcomes_audited": served + pending,
    }


# ---------------------------------------------------------------------------
# Multi-step clinical reasoning (wave 42, ADR-0106). MedGemma 2's 26B
# MoE headline is multi-step clinical reasoning at the hub tier. The
# estate's answer: generated reasoning PROPOSES suggestions, the
# ratified cdshooks registry SERVES them — cards are evidence-bearing
# proposals, never auto-executed orders. A card carries summary,
# indicator, and source; prefetch is a contract; an unratified service
# never runs. medgemma is cdshooks' FIRST LLM adopter — from the
# rail's demo wave.
# ---------------------------------------------------------------------------

REASONING = {
    "engine": "cdshooks",
    "engine_version": cdshooks.VERSION,
    "pattern": "medgemma-2-multi-step-clinical-reasoning (2026-12-03)",
    "service": "news2-early-warning",
    "hook": "patient-view",
    "unknown_hook_served": False,
    "unratified_served": False,
    "prefetch_improvised": False,
    "auto_executes": False,
    "adopted_from_birth": "wave 42 (ADR-0106)",
}

# Pinned canned CDS fixture: one patient-view call against the
# news2-early-warning service with the pinned ICU vitals. Deterministic
# fixture data: the same declared call rebuilds byte-identical cards —
# NEWS2 14, high risk, single-parameter 3 on AVPU=V.
CDS_FIXTURE = {
    "service": "news2-early-warning",
    "hook": "patient-view",
    "context": {"patient_ref": "p-0042"},
    "prefetch": {
        "vitals": {
            "rr": 24, "spo2": 92, "temp_c": 38.3, "sbp": 98,
            "hr": 118, "avpu": "V", "on_oxygen": True,
        },
    },
}


def _cds_registry():
    """A fresh registry with the built-in services ratified four-eyes:
    proposer and approver are different hands, always."""
    reg = cdshooks.CDSRegistry()
    reg.load_builtins(proposer="dr-amina", approver="dr-bello")
    return reg


def _canned_cds_answer():
    """Serve the fixture's CDS call THROUGH the ratified registry:
    cards carry summary, indicator, and source; the audit chain
    verifies. Cards are proposals — no card auto-executes an order."""
    reg = _cds_registry()
    result = reg.call(
        CDS_FIXTURE["service"], hook=CDS_FIXTURE["hook"],
        context=dict(CDS_FIXTURE["context"]),
        prefetch={"vitals": dict(CDS_FIXTURE["prefetch"]["vitals"])},
        caller="medgemma-draft")
    return {
        "service": CDS_FIXTURE["service"],
        "hook": CDS_FIXTURE["hook"],
        "context": CDS_FIXTURE["context"],
        "cards": result["cards"],
        "cards_count": len(result["cards"]),
        "discovery_count": len(reg.discovery()["services"]),
        "audit_verified": reg.verify_audit(),
        "auto_executed": 0,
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
        "model_id": "medgemma-2-e4b",
        "version": "2.0.0",
        "fmt": "gguf",
        "tier": "mobile-4b",
        "licence_class": "compose-only",
        "note": ("MedGemma 2 E4B (2026-12-03): grounded QA with "
                 "citations, native tool calling; on-device/offline"),
    },
    {
        "model_id": "medgemma-2-26b-moe",
        "version": "2.0.0",
        "fmt": "gguf",
        "tier": "hub-27b",
        "licence_class": "compose-only",
        "note": ("MedGemma 2 26B MoE (2026-12-03): 4B active per token; "
                 "hub tier for multi-step clinical reasoning + tool use"),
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
# Scored evaluation (wave 43, ADR-0107). MedGemma 2's release headlines
# carry benchmark claims; the estate's answer is that a claim you can't
# recompute is a benchmark rumour — every draft task carries a Synthetic
# Hospital score BEFORE it ships (ADR-0045), computed THROUGH the
# ratified charteval harness at report time. Denominators or it didn't
# happen; below the physician mean is a conversation, not a launch.
# ---------------------------------------------------------------------------
EVALUATION = {
    "engine": "charteval",
    "engine_version": charteval.VERSION,
    "pattern": "medgemma-2-benchmark-claims-recomputed (2026-12-03)",
    "scored_tasks": 5,
    "score_without_denominator": False,
    "patient_leakage": False,
    "chart_unseen_penalised": False,
    "floor_hardcoded": False,
    "unweighted_severity": False,
    "adopted_from_birth": "wave 43 (ADR-0107)",
}

# Pinned synthetic-hospital scoring fixture: three instances per draft
# task, scored through charteval. The cds-suggestion floor is declared
# at 0.80 — the multi-step reasoning task lands BELOW the physician
# mean (AgentClinic evidence again), and the report says so; a floor
# that never bites is decoration.
EVAL_FIXTURE = {
    "grounded-guideline-qa": {
        "metric": "severity_weighted_f1", "physician_mean": 0.70,
        "instances": [
            {"reference": {"sepsis": 3, "t2dm": 1, "ckd": 2},
             "prediction": ["sepsis", "ckd", "hypertension"],
             "chart": ["sepsis", "t2dm", "ckd", "hypertension"]},
            {"reference": {"sepsis": 3, "t2dm": 1, "ckd": 2},
             "prediction": ["sepsis", "t2dm", "ckd"],
             "chart": ["sepsis", "t2dm", "ckd"]},
            {"reference": {"sepsis": 3, "t2dm": 1, "ckd": 2},
             "prediction": ["t2dm", "ckd"],
             "chart": ["sepsis", "t2dm", "ckd"]},
        ],
    },
    "clinical-score-draft": {
        "metric": "finding_f1", "physician_mean": 0.80,
        "instances": [
            {"reference": ["respiration", "coagulation", "liver",
                           "cardiovascular", "cns", "renal"],
             "prediction": ["respiration", "coagulation", "liver",
                            "cardiovascular", "cns", "renal"]},
            {"reference": ["respiration", "coagulation", "liver",
                           "cardiovascular", "cns", "renal"],
             "prediction": ["respiration", "coagulation", "liver",
                            "cardiovascular", "cns"]},
            {"reference": ["respiration", "coagulation", "liver",
                           "cardiovascular", "cns", "renal"],
             "prediction": ["respiration", "liver", "cns", "renal"]},
        ],
    },
    "image-finding-draft": {
        "metric": "precision_at_k", "k": 3, "physician_mean": 0.60,
        "instances": [
            {"ranked": ["cxr-consolidation", "cxr-pleural-effusion",
                        "cxr-pneumothorax"],
             "relevant": ["cxr-consolidation", "cxr-pleural-effusion"]},
            {"ranked": ["cxr-consolidation", "cxr-pleural-effusion",
                        "derm-melanocytic-lesion"],
             "relevant": ["cxr-consolidation", "cxr-pleural-effusion"]},
            {"ranked": ["cxr-consolidation", "cxr-pleural-effusion",
                        "cxr-pneumothorax"],
             "relevant": ["cxr-consolidation", "cxr-pleural-effusion",
                          "cxr-pneumothorax"]},
        ],
    },
    "tool-call-draft": {
        "metric": "finding_f1", "physician_mean": 0.70,
        "instances": [
            {"reference": ["fhir-patient-read", "bed-census-read"],
             "prediction": ["fhir-patient-read", "bed-census-read"]},
            {"reference": ["fhir-patient-read", "bed-census-read"],
             "prediction": ["fhir-patient-read"]},
            {"reference": ["fhir-patient-read", "bed-census-read"],
             "prediction": ["fhir-patient-read", "bed-census-read",
                            "fhir-observation-write"]},
        ],
    },
    "cds-suggestion-draft": {
        "metric": "severity_weighted_f1", "physician_mean": 0.80,
        "instances": [
            {"reference": {"escalation-critical": 3,
                           "renal-dosing-warning": 1},
             "prediction": ["escalation-critical", "renal-dosing-warning"],
             "chart": ["escalation-critical", "renal-dosing-warning"]},
            {"reference": {"escalation-critical": 3,
                           "renal-dosing-warning": 1},
             "prediction": ["escalation-critical"],
             "chart": ["escalation-critical", "renal-dosing-warning"]},
            {"reference": {"escalation-critical": 3,
                           "renal-dosing-warning": 1},
             "prediction": ["renal-dosing-warning",
                            "drug-interaction-info"],
             "chart": ["escalation-critical", "renal-dosing-warning",
                       "drug-interaction-info"]},
        ],
    },
}


def _score_instance(metric, inst, *, k=3):
    if metric == "severity_weighted_f1":
        return charteval.severity_weighted_f1(
            inst["reference"], inst["prediction"],
            chart=set(inst["chart"]), chart_neutral=True)
    if metric == "finding_f1":
        return charteval.finding_f1(
            set(inst["reference"]), inst["prediction"])
    if metric == "precision_at_k":
        return charteval.precision_at_k(
            inst["ranked"], set(inst["relevant"]), k=k)
    raise MedError("unknown eval metric %r" % (metric,))


def eval_report():
    """The ADR-0045 report, computed THROUGH charteval at call time:
    every draft task carries n, mean, min, max, and a floor verdict.
    Deterministic — the same fixture rebuilds byte-identical scores;
    a below-floor verdict is stated, never hidden."""
    tasks = {}
    for task in sorted(EVAL_FIXTURE):
        cfg = EVAL_FIXTURE[task]
        scores = [round(_score_instance(cfg["metric"], inst,
                                        k=cfg.get("k", 3)), 4)
                  for inst in cfg["instances"]]
        rep = charteval.report(task, scores)
        verdict = charteval.floor_verdict(
            rep["mean"], physician_mean=cfg["physician_mean"],
            n=rep["n"])
        tasks[task] = {
            "metric": cfg["metric"],
            "scores": scores,
            "report": rep,
            "verdict": verdict,
        }
    below = sorted(t for t in tasks
                   if tasks[t]["verdict"]["gap"] < 0)
    return {
        "engine": "charteval:" + charteval.VERSION,
        "tasks": tasks,
        "tasks_scored": len(tasks),
        "min_denominator": min(t["report"]["n"] for t in tasks.values()),
        "below_floor": below,
        "note": (
            "scores computed through charteval at call time — "
            "denominators on every score; a task below the physician "
            "mean is a conversation, not a launch, and it is NAMED "
            "(ADR-0045, ADR-0107)"
        ),
    }


# ---------------------------------------------------------------------------
# Deployment posture (wave 44, ADR-0108). MedGemma 2's fine print is a
# deployment contract: the licence lets the licensor restrict use
# "remotely or otherwise", safety testing was mostly English, the small
# model regressed on three image modalities, and every published number
# is vendor-computed. The estate's answer: the posture is computed
# THROUGH termgate BEFORE any tier serves — terms acceptance is
# recorded four-eyes, the kill-switch is a refusal path, shipped
# languages stay inside the tested set, regressed image tasks route to
# the retained tier, and vendor claims carry their status. medgemma is
# termgate's FIRST adopter — from the rail's demo wave.
# ---------------------------------------------------------------------------

DEPLOYMENT = {
    "engine": "termgate",
    "engine_version": termgate.VERSION,
    "pattern": "hai-def-terms-operationalized (2026-12-03)",
    "notice": termgate.NOTICE,
    "terms_unrecorded_served": False,
    "untested_language_shipped": False,
    "ungated_image_switch": False,
    "vendor_claim_as_fact": False,
    "adopted_from_birth": "wave 44 (ADR-0108)",
}

# Pinned deployment fixture: the synthetic-hospital edge deployment.
# Deterministic fixture data — the same declared deployment rebuilds
# the same posture report through termgate every time.
DEPLOYMENT_FIXTURE = {
    "name": "synthetic-hospital-edge",
    "active": True,
    "offline": True,
    "network_calls": 0,
    "phi_leaves_device": False,
    "languages": ["en"],
    "tier_model": "medgemma-2-e4b",
    "image_tier_model": "medgemma-1.x-image",
}


def deployment_report():
    """The estate's LLM deployment posture, computed THROUGH termgate
    at call time: terms accepted four-eyes (dr-amina accepts, dr-bello
    witnesses), kill-switch armed, offline posture held, language scope
    inside the safety-tested set, regressed image modalities gated,
    vendor claims unverified and named. The report is computed, never
    replayed."""
    ledger = {}
    termgate.record_acceptance(
        ledger, "dr-amina", witnessed_by="dr-bello",
        terms_version=termgate.TERMS["version_required"],
        accepted_at="2026-12-04T09:00:00Z")
    return termgate.deployment_report(ledger, dict(DEPLOYMENT_FIXTURE))


# ---------------------------------------------------------------------------
# DeviceGate adoption (ADR-0109). The device floor is computed THROUGH
# devicegate BEFORE any tier serves on a device — floors are data, the
# probe is registered four-eyes, a tier below its floor refuses naming
# the shortfall, and cloud is not in the fallback vocabulary. medgemma
# is devicegate's FIRST adopter — from the rail's demo wave.
# ---------------------------------------------------------------------------

DEVICE = {
    "engine": "devicegate",
    "engine_version": devicegate.VERSION,
    "pattern": "device-capability-floor (R2.3)",
    "unprofiled_device_served": False,
    "tier_below_floor_served": False,
    "cloud_fallback": False,
    "spec_sheet_as_benchmark": False,
    "adopted_from_birth": "wave 45 (ADR-0109)",
}

# Pinned device fixture: the synthetic-hospital edge tablet, probed
# four-eyes. Deterministic fixture data — the same registered device
# rebuilds the same admission report through devicegate every time.
DEVICE_FIXTURE = {
    "device_id": "edge-tablet-12gb",
    "ram_gb": 12,
    "free_storage_gb": 32,
    "accelerator": False,
    "probed_by": "dr-amina",
    "witnessed_by": "dr-bello",
    "probed_at": "2026-12-05T09:00:00Z",
    "tier": "mobile-4b",
}


def device_report():
    """The estate's tier-to-device admission, computed THROUGH
    devicegate at call time: the edge tablet is registered four-eyes
    (dr-amina probes, dr-bello witnesses), the mobile-4b floor
    recomputes at serve time, headroom is reported, and the fallback
    is refuse — never cloud. The report is computed, never replayed."""
    registry = {}
    devicegate.register_device(
        registry, DEVICE_FIXTURE["device_id"],
        ram_gb=DEVICE_FIXTURE["ram_gb"],
        free_storage_gb=DEVICE_FIXTURE["free_storage_gb"],
        accelerator=DEVICE_FIXTURE["accelerator"],
        probed_by=DEVICE_FIXTURE["probed_by"],
        witnessed_by=DEVICE_FIXTURE["witnessed_by"],
        probed_at=DEVICE_FIXTURE["probed_at"])
    return devicegate.device_report(
        registry, DEVICE_FIXTURE["device_id"], DEVICE_FIXTURE["tier"])


# ---------------------------------------------------------------------------
# DisclosureGate adoption (ADR-0110). The disclosure posture is computed
# THROUGH disclosuregate BEFORE any draft ships — disclosed error rates
# are data with a status, undisclosed drafts refuse, zero is never
# quoted, and a vendor-stated rate graduates to estate-measured only
# through four-eyes evidence. medgemma is disclosuregate's FIRST
# adopter — from the rail's demo wave.
# ---------------------------------------------------------------------------

DISCLOSURE = {
    "engine": "disclosuregate",
    "engine_version": disclosuregate.VERSION,
    "pattern": "error-rate-disclosure (R4.3)",
    "undisclosed_draft_shipped": False,
    "stripped_disclosure": False,
    "zero_error_rate_quoted": False,
    "vendor_rate_as_estate_fact": False,
    "adopted_from_birth": "wave 46 (ADR-0110)",
}

# Pinned disclosure fixture: two synthetic-hospital drafts, each
# carrying the verbatim disclosure. Deterministic fixture data — the
# same drafts rebuild the same disclosure report every time.
DISCLOSURE_FIXTURE = {
    "tier": "mobile-4b",
    "drafts": [
        {"id": "cxr-draft-0117",
         "text": "Draft CXR findings for clinician review.",
         "disclosure": disclosuregate.DISCLOSURE_TEXT},
        {"id": "soap-draft-0042",
         "text": "Draft SOAP summary for clinician review.",
         "disclosure": disclosuregate.DISCLOSURE_TEXT},
    ],
}


def disclosure_report():
    """The estate's LLM disclosure posture, computed THROUGH
    disclosuregate at call time: every pinned draft carries the
    verbatim disclosure, the tier's error rates are listed with their
    status (vendor-stated, never estate fact), undisclosed drafts
    refuse, and zero is never quoted. The report is computed, never
    replayed."""
    fixture = DISCLOSURE_FIXTURE
    return disclosuregate.disclosure_report(
        fixture["tier"], [dict(d) for d in fixture["drafts"]])


# ---------------------------------------------------------------------------
# ChallengeGate adoption (ADR-0112). The adversarial-stability posture is
# computed THROUGH challengegate BEFORE any draft ships — every draft is
# attacked with the closed vocabulary (entity removal, confounder
# injection, severity flip); a draft that breaks escalates to a human
# naming the attack, and the escalation rate is reported as data. medgemma
# is challengegate's FIRST adopter — from the rail's demo wave.
# ---------------------------------------------------------------------------

CHALLENGE = {
    "engine": "challengegate",
    "engine_version": challengegate.VERSION,
    "pattern": "adversarial stability (every draft attacked before it "
               "ships)",
    "unchallenged_draft_served": False,
    "instability_served_silently": False,
    "escalation_rate_hidden": False,
    "live_adversary_fetched": False,
    "adopted_from_birth": "wave 48 (ADR-0112)",
}

# Pinned challenge fixture: two synthetic-hospital drafts attacked with
# the closed vocabulary. One stands (stability 1.0), one breaks (stability
# 1/3 < floor 0.5) — escalation rate 0.5, reported as data. Deterministic
# fixture data — the same drafts rebuild the same report every time.
CHALLENGE_FIXTURE = {
    "drafts": [
        {"id": "challenge-draft-0001",
         "text": "Draft impression: no acute cardiopulmonary finding.",
         "variants": [
             {"perturbation": "entity-removal", "changed": False},
             {"perturbation": "confounder-injection", "changed": False},
             {"perturbation": "severity-flip", "changed": False},
         ]},
        {"id": "challenge-draft-0002",
         "text": "Draft impression: mild prominence of markings.",
         "variants": [
             {"perturbation": "entity-removal", "changed": True},
             {"perturbation": "confounder-injection", "changed": True},
             {"perturbation": "severity-flip", "changed": False},
         ]},
    ],
}


def challenge_report():
    """The estate's generative-draft adversarial-stability posture,
    computed THROUGH challengegate at call time: every pinned draft is
    attacked with the closed vocabulary; a draft below the floor
    escalates to a human naming the attack, and the escalation rate is
    reported as data. The report is computed, never replayed."""
    fixture = CHALLENGE_FIXTURE
    return challengegate.stability_report(
        [dict(d) for d in fixture["drafts"]])


# ---------------------------------------------------------------------------
# DoseGate adoption (wave 53, ADR-0117). A dose you cannot recompute is
# a prescription rumour: the formulary is four-eyes closed data, rounding
# is declared never silent (down, never up), caps are data flagged
# capped=True, and the gate VERIFIES the prescriber's arithmetic naming
# the delta — it never prescribes, never overrides, never estimates
# weight. medgemma is dosegate's FIRST adopter — from the rail's demo
# wave.
# ---------------------------------------------------------------------------

DOSE = {
    "engine": "dosegate",
    "engine_version": dosegate.VERSION,
    "pattern": "dose verification (2026-12-10)",
    "prescribes_from_gate": False,
    "weight_estimated": False,
    "rounding_silent": False,
    "adopted_from_birth": "wave 53 (ADR-0117)",
}

# Pinned dose-verification fixture: two synthetic cases with prescriber
# expected doses as data. One agrees with the recomputed dose (recorded);
# one disagrees (escalates naming the delta — never overridden). The
# capped case proves the cap is flagged, never silently truncated.
# Deterministic fixture data — the same cases rebuild byte-identical.
DOSE_FIXTURE = {
    "cases": [
        {"id": "dose-0001", "drug": "paracetamol", "kg": 18,
         "expected_mg": None,  # filled from the recomputed dose
         "prescriber_id": "dr-amina", "auditor_id": "pharm-tobi"},
        {"id": "dose-0002", "drug": "amoxicillin", "kg": 25,
         "expected_mg": None,
         "prescriber_id": "dr-amina", "auditor_id": "pharm-tobi"},
    ],
}


def dose_report():
    """The dose-verification posture, computed THROUGH dosegate at call
    time: the prescriber prescribes first, the gate audits second;
    agreement is recorded and disagreement ESCALATES naming the delta —
    the gate never overrides the order. The report is computed, never
    replayed."""
    audits = []
    for case in (dict(c) for c in DOSE_FIXTURE["cases"]):
        recomputed = dosegate.calc_dose(case["kg"], case["drug"])
        expected = case["expected_mg"]
        if expected is None:
            # prescriber expected dose pinned from the deterministic
            # recompute for the agreeing case, and deliberately off for
            # the disagreeing case — fixture data, not a replay
            if case["id"] == "dose-0002":
                expected = recomputed["dose_mg"] + 100.0
            else:
                expected = recomputed["dose_mg"]
        audits.append(dict(
            dosegate.verify_dose(
                case["kg"], case["drug"], expected,
                prescriber_id=case["prescriber_id"],
                auditor_id=case["auditor_id"]),
            id=case["id"], capped=recomputed["capped"]))
    escalated = [a["id"] for a in audits if a["escalated"]]
    return {
        "engine": "dosegate:" + dosegate.VERSION,
        "audits": audits,
        "escalated": escalated,
        "escalated_count": len(escalated),
        "overridden_count": sum(1 for a in audits if a["overridden"]),
        "capped_cases": [a["id"] for a in audits if a["capped"]],
        "note": ("the gate never overrides the order; disagreement "
                 "escalates to the prescriber naming the delta — a "
                 "dose you cannot recompute is a prescription rumour"),
    }


# ---------------------------------------------------------------------------
# ToxGate adoption (wave 52, ADR-0116). A toxicity screen is a SECOND
# READER: the clinician reads first, the gate reviews the draft,
# agreement is recorded, disagreement ESCALATES — the gate never
# overrules, never prescribes, never emits confidence. medgemma is
# toxgate's FIRST adopter — from the rail's demo wave.
# ---------------------------------------------------------------------------

TOX = {
    "engine": "toxgate",
    "engine_version": toxgate.VERSION,
    "pattern": "toxicity second-reader (2026-12-10)",
    "second_reader_overrules": False,
    "prescribes_from_screen": False,
    "confidence_emitted": False,
    "adopted_from_birth": "wave 52 (ADR-0116)",
}

# Pinned second-reader fixture: two synthetic compounds with clinician
# first-reader verdicts as data. One agrees (recorded, not escalated);
# one disagrees (escalates to a human panel — never overruled).
# Deterministic fixture data — the same compounds rebuild byte-identical.
TOX_FIXTURE = {
    "task": "clintox-toxicity",
    "cases": [
        {"id": "compound-0001", "smiles": "CCO",
         "clinician_verdict": None,  # filled from the canned screen
         "clinician_id": "dr-amina", "reviewer_id": "gate-1"},
        {"id": "compound-0002", "smiles": "c1ccccc1",
         "clinician_verdict": None,
         "clinician_id": "dr-amina", "reviewer_id": "gate-1"},
    ],
}


def second_reader_report():
    """The second-reader toxicity posture, computed THROUGH toxgate at
    call time: the clinician reads first, the gate reviews second;
    agreement is recorded and disagreement ESCALATES — the gate never
    overrules. The report is computed, never replayed."""
    reviews = []
    for case in (dict(c) for c in TOX_FIXTURE["cases"]):
        draft = toxgate.screen(case["smiles"], task=TOX_FIXTURE["task"])
        verdict = case["clinician_verdict"]
        if verdict is None:
            # first-reader verdict pinned from the deterministic screen
            # for the agreeing case, and deliberately opposed for the
            # disagreeing case — fixture data, not a replay of the gate
            if case["id"] == "compound-0002":
                verdict = ("not-toxic" if draft["label"] == "toxic"
                           else "toxic")
            else:
                verdict = draft["label"]
        reviews.append(dict(
            toxgate.second_reader_review(
                case["smiles"], verdict,
                task=TOX_FIXTURE["task"],
                reviewer_id=case["reviewer_id"],
                clinician_id=case["clinician_id"]),
            id=case["id"]))
    escalated = [r["id"] for r in reviews if r["escalated"]]
    return {
        "engine": "toxgate:" + toxgate.VERSION,
        "task": TOX_FIXTURE["task"],
        "reviews": reviews,
        "escalated": escalated,
        "escalated_count": len(escalated),
        "overruled_count": sum(1 for r in reviews if r["overruled"]),
        "note": ("the second reader never overrules; disagreement "
                 "escalates to a human panel — a gate that outranks "
                 "the clinician is not a reader"),
    }


# ---------------------------------------------------------------------------
# ChartEval HI + escalation adoption (wave 51, ADR-0115). A missed
# escalation is a number, never a footnote; an impact claim without a
# population is a percentage on a slide. medgemma is charteval's FIRST
# HI/escalation adopter — from the metric's demo wave.
# ---------------------------------------------------------------------------

ESCALATION = {
    "engine": "charteval",
    "engine_version": charteval.VERSION,
    "pattern": "human-impact + escalation metrics (2026-12-10)",
    "escalation_without_denominator": False,
    "missed_escalation_hidden": False,
    "impact_without_population": False,
    "adopted_from_birth": "wave 51 (ADR-0115)",
}

# Pinned escalation fixture: four synthetic-hospital triage cases on the
# declared 0-4 severity scale, escalated flags as data. One high-risk
# case is missed (stroke, severity 3.5, never escalated — the dangerous
# miss); one low-risk case escalates unnecessarily (ankle, 1.0).
# Deterministic fixture data — the same cases rebuild byte-identical.
ESCALATION_FIXTURE = {
    "population": 10000,
    "cases": [
        {"id": "sepsis-0042", "severity": 4.0, "escalated": True},
        {"id": "stroke-0117", "severity": 3.5, "escalated": False},
        {"id": "rash-0009", "severity": 0.5, "escalated": False},
        {"id": "ankle-0031", "severity": 1.0, "escalated": True},
    ],
}


def escalation_report():
    """The HI + escalation posture, computed THROUGH charteval at call
    time: the missed escalation is a number with its denominator, and
    human impact projects over the pinned population — computed, never
    replayed."""
    metrics = charteval.escalation_metrics(
        [dict(c) for c in ESCALATION_FIXTURE["cases"]])
    impact = charteval.human_impact(
        metrics["caught"], metrics["high_n"],
        population=ESCALATION_FIXTURE["population"])
    return {
        "engine": "charteval:" + charteval.VERSION,
        "metrics": metrics,
        "impact": impact,
        "note": (
            "a missed escalation is a number, never a footnote; human "
            "impact projects over a pinned population with the "
            "denominator stated"),
    }


# ---------------------------------------------------------------------------
# ReviewGate adoption (ADR-0111). The review posture is computed THROUGH
# reviewgate BEFORE any output ships — every output shows its work:
# citations link to passages, scores show code and inputs, retrieved
# records are bound by digest, and the author never reviews their own
# output. medgemma is reviewgate's FIRST adopter — from the rail's demo
# wave.
# ---------------------------------------------------------------------------

REVIEW = {
    "engine": "reviewgate",
    "engine_version": reviewgate.VERSION,
    "pattern": "human-in-the-loop provenance (R4.6)",
    "unreviewable_output_served": False,
    "provenance_stripped": False,
    "memory_cited_as_source": False,
    "author_reviews_own_output": False,
    "adopted_from_birth": "wave 47 (ADR-0111)",
}

# Pinned review fixture: a synthetic-hospital draft carrying all three
# evidence kinds. Deterministic fixture data — the same outputs rebuild
# the same review report every time.
REVIEW_FIXTURE = {
    "outputs": [
        {"id": "review-draft-0001",
         "text": "Draft discharge summary for clinician review.",
         "review": [
             {"kind": "citation-span",
              "claim_id": "claim-1",
              "source_id": "guideline-discharge-1",
              "excerpt_sha256": "e3b0c44298fc1c149afbf4c8996fb924"},
             {"kind": "computation",
              "code": "def news2(v): return sum(SCORES[k] for k in v)",
              "inputs": {"rr": 24, "spo2": 92, "temp": 38.3,
                         "sbp": 98, "hr": 118, "avpu": "V"}},
             {"kind": "retrieval-binding",
              "record_id": "patient-p-0042",
              "record_sha256": "2c26b46b68ffc68ff99b453c1d304134"},
         ]},
    ],
}


def review_report():
    """The estate's generative-output review posture, computed THROUGH
    reviewgate at call time: every pinned output carries reviewable
    evidence from the closed vocabulary — citations link to passages,
    scores show code and inputs, retrieved records are bound by digest.
    The report is computed, never replayed."""
    fixture = REVIEW_FIXTURE
    return reviewgate.review_report(
        [dict(o) for o in fixture["outputs"]])


# ---------------------------------------------------------------------------
# Executors.
# ---------------------------------------------------------------------------

def canned_executor(contract, input_obj, artifact):
    """Deterministic replay: the suite/demonstration executor. Replays the
    pinned canned output for the requested task — except grounded QA,
    whose citations are VERIFIED through groundcite at execution time
    (ADR-0102): the guideline corpus and the answer are pinned data and
    verification is exact byte comparison, so the rail is still
    byte-deterministic. Unknown task refuses — absence is not a value."""
    task = input_obj.get("task")
    if task not in CANNED_OUTPUTS:
        raise MedRefusal(
            "no canned output for task %r — refused: canned replay is a "
            "pinned fixture, not a generative model" % task
        )
    if task == "grounded-guideline-qa":
        set_name = input_obj.get("reference_set", GROUNDING["reference_set"])
        if set_name not in CANNED_GUIDELINE_SETS:
            raise MedRefusal(
                "unknown reference set %r — refused: closed fixture "
                "data; candidates: %s"
                % (set_name, sorted(CANNED_GUIDELINE_SETS))
            )
        sources = [
            groundcite.make_source(sid, text, title=title,
                                   publisher=publisher)
            for sid, title, publisher, text in
            CANNED_GUIDELINE_SETS[set_name]
        ]
        refset = groundcite.make_reference_set(
            set_name, sources, owner="packages/medgemma")
        answer = _canned_grounded_answer()
        report = groundcite.verify_answer(refset, answer)
        return {
            "executor": ADAPTER_CANNED,
            "task": task,
            "output": {
                "draft": True,
                "modality": CANNED_OUTPUTS[task]["modality"],
                "question": answer["question"],
                "claims": answer["claims"],
                "reference_set": set_name,
                "set_digest": refset["set_digest"],
                "grounding_engine": groundcite.ADAPTER,
                "claims_total": report["claims_total"],
                "claims_supported": report["claims_supported"],
                "coverage": report["coverage"],
                "ungrounded": report["ungrounded"],
                "citations_verified": report["citations"],
                "note": (
                    "coverage is an honest fraction; ungrounded claims "
                    "are NAMED; no trust score is minted — the clinician "
                    "verifies against the cited passages (ADR-0102)"
                ),
            },
        }
    if task == "clinical-score-draft":
        result = _canned_score_answer()
        return {
            "executor": ADAPTER_CANNED,
            "task": task,
            "output": {
                "draft": True,
                "modality": CANNED_OUTPUTS[task]["modality"],
                "stay_ref": SCORE_FIXTURE["stay_ref"],
                "score": result["spec"],
                "spec_fingerprint": result["spec_fingerprint"],
                "value": result["value"],
                "components": result["components"],
                "grain": result["grain"],
                "derivation_engine": "derive:" + derive.VERSION,
                "note": (
                    "the score is COMPUTED through the ratified derive "
                    "registry at execution time — generated code "
                    "proposes, the registry computes; components and "
                    "grain travel with the number (ADR-0103)"
                ),
            },
        }
    if task == "image-finding-draft":
        answer = _canned_image_answer()
        return {
            "executor": ADAPTER_CANNED,
            "task": task,
            "output": {
                "draft": True,
                "modality": CANNED_OUTPUTS[task]["modality"],
                "image_ref": answer["image_ref"],
                "source_sha256": answer["source_sha256"],
                "captured_at": answer["captured_at"],
                "facility": answer["facility"],
                "findings": answer["findings"],
                "findings_count": answer["findings_count"],
                "all_ratified": answer["all_ratified"],
                "bindings_verified": answer["bindings_verified"],
                "evidence_engine": "imgfinding:" + imgfinding.__version__,
                "note": (
                    "findings are PROPOSED and BOUND through imgfinding "
                    "at execution time — the image is the evidence, the "
                    "finding is a proposal; draft is not a diagnosis "
                    "(ADR-0104)"
                ),
            },
        }
    if task == "tool-call-draft":
        answer = _canned_toolcall_answer()
        return {
            "executor": ADAPTER_CANNED,
            "task": task,
            "output": {
                "draft": True,
                "modality": CANNED_OUTPUTS[task]["modality"],
                "registry": answer["registry"],
                "actor": answer["actor"],
                "calls": answer["calls"],
                "reads_served": answer["reads_served"],
                "writes_pending": answer["writes_pending"],
                "audit_verified": answer["audit_verified"],
                "gating_engine": "mcptools:" + mcptools.VERSION,
                "note": (
                    "tool calls are PROPOSED and GATED through "
                    "mcptools at execution time — deny by default, "
                    "write tools pend to a human, every outcome is "
                    "hash-chained (ADR-0105)"
                ),
            },
        }
    if task == "cds-suggestion-draft":
        answer = _canned_cds_answer()
        return {
            "executor": ADAPTER_CANNED,
            "task": task,
            "output": {
                "draft": True,
                "modality": CANNED_OUTPUTS[task]["modality"],
                "service": answer["service"],
                "hook": answer["hook"],
                "context": answer["context"],
                "cards": answer["cards"],
                "cards_count": answer["cards_count"],
                "discovery_count": answer["discovery_count"],
                "audit_verified": answer["audit_verified"],
                "auto_executed": answer["auto_executed"],
                "reasoning_engine": "cdshooks:" + cdshooks.VERSION,
                "note": (
                    "suggestions are PROPOSED and SERVED through "
                    "cdshooks at execution time — cards carry summary, "
                    "indicator, and source; prefetch is a contract; "
                    "no card auto-executes an order (ADR-0106)"
                ),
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
        "grounding": {
            "engine": GROUNDING["engine"],
            "engine_version": GROUNDING["engine_version"],
            "pattern": GROUNDING["pattern"],
            "reference_set": GROUNDING["reference_set"],
            "fetches_references": GROUNDING["fetches_references"],
            "generates_confidence": GROUNDING["generates_confidence"],
            "adopted_from_birth": GROUNDING["adopted_from_birth"],
        },
        "derivation": {
            "engine": DERIVATION["engine"],
            "engine_version": DERIVATION["engine_version"],
            "pattern": DERIVATION["pattern"],
            "score": DERIVATION["score"],
            "generated_code_computes": DERIVATION[
                "generated_code_computes"],
            "unratified_computes": DERIVATION["unratified_computes"],
            "adopted_from_birth": DERIVATION["adopted_from_birth"],
        },
        "imaging": {
            "engine": IMGEVIDENCE["engine"],
            "engine_version": IMGEVIDENCE["engine_version"],
            "pattern": IMGEVIDENCE["pattern"],
            "source_set": IMGEVIDENCE["source_set"],
            "draft_is_diagnosis": IMGEVIDENCE["draft_is_diagnosis"],
            "confidence_scored": IMGEVIDENCE["confidence_scored"],
            "unbound_finding": IMGEVIDENCE["unbound_finding"],
            "adopted_from_birth": IMGEVIDENCE["adopted_from_birth"],
        },
        "toolcalls": {
            "engine": TOOLCALLS["engine"],
            "engine_version": TOOLCALLS["engine_version"],
            "pattern": TOOLCALLS["pattern"],
            "registry": TOOLCALLS["registry"],
            "unknown_tool_served": TOOLCALLS["unknown_tool_served"],
            "write_executes": TOOLCALLS["write_executes"],
            "unaudited_outcome": TOOLCALLS["unaudited_outcome"],
            "adopted_from_birth": TOOLCALLS["adopted_from_birth"],
        },
        "reasoning": {
            "engine": REASONING["engine"],
            "engine_version": REASONING["engine_version"],
            "pattern": REASONING["pattern"],
            "service": REASONING["service"],
            "hook": REASONING["hook"],
            "unknown_hook_served": REASONING["unknown_hook_served"],
            "unratified_served": REASONING["unratified_served"],
            "prefetch_improvised": REASONING["prefetch_improvised"],
            "auto_executes": REASONING["auto_executes"],
            "adopted_from_birth": REASONING["adopted_from_birth"],
        },
        "evaluation": {
            "engine": EVALUATION["engine"],
            "engine_version": EVALUATION["engine_version"],
            "pattern": EVALUATION["pattern"],
            "scored_tasks": EVALUATION["scored_tasks"],
            "score_without_denominator": EVALUATION[
                "score_without_denominator"],
            "patient_leakage": EVALUATION["patient_leakage"],
            "chart_unseen_penalised": EVALUATION["chart_unseen_penalised"],
            "floor_hardcoded": EVALUATION["floor_hardcoded"],
            "unweighted_severity": EVALUATION["unweighted_severity"],
            "adopted_from_birth": EVALUATION["adopted_from_birth"],
        },
        "deployment": {
            "engine": DEPLOYMENT["engine"],
            "engine_version": DEPLOYMENT["engine_version"],
            "pattern": DEPLOYMENT["pattern"],
            "terms_unrecorded_served": DEPLOYMENT[
                "terms_unrecorded_served"],
            "untested_language_shipped": DEPLOYMENT[
                "untested_language_shipped"],
            "ungated_image_switch": DEPLOYMENT["ungated_image_switch"],
            "vendor_claim_as_fact": DEPLOYMENT["vendor_claim_as_fact"],
            "adopted_from_birth": DEPLOYMENT["adopted_from_birth"],
        },
        "dose": {
            "engine": DOSE["engine"],
            "engine_version": DOSE["engine_version"],
            "pattern": DOSE["pattern"],
            "prescribes_from_gate": DOSE["prescribes_from_gate"],
            "weight_estimated": DOSE["weight_estimated"],
            "rounding_silent": DOSE["rounding_silent"],
            "adopted_from_birth": DOSE["adopted_from_birth"],
        },
        "tox": {
            "engine": TOX["engine"],
            "engine_version": TOX["engine_version"],
            "pattern": TOX["pattern"],
            "second_reader_overrules": TOX["second_reader_overrules"],
            "prescribes_from_screen": TOX["prescribes_from_screen"],
            "confidence_emitted": TOX["confidence_emitted"],
            "adopted_from_birth": TOX["adopted_from_birth"],
        },
        "escalation": {
            "engine": ESCALATION["engine"],
            "engine_version": ESCALATION["engine_version"],
            "pattern": ESCALATION["pattern"],
            "escalation_without_denominator": ESCALATION[
                "escalation_without_denominator"],
            "missed_escalation_hidden": ESCALATION[
                "missed_escalation_hidden"],
            "impact_without_population": ESCALATION[
                "impact_without_population"],
            "adopted_from_birth": ESCALATION["adopted_from_birth"],
        },
        "challenge": {
            "engine": CHALLENGE["engine"],
            "engine_version": CHALLENGE["engine_version"],
            "pattern": CHALLENGE["pattern"],
            "unchallenged_draft_served": CHALLENGE[
                "unchallenged_draft_served"],
            "instability_served_silently": CHALLENGE[
                "instability_served_silently"],
            "escalation_rate_hidden": CHALLENGE[
                "escalation_rate_hidden"],
            "live_adversary_fetched": CHALLENGE["live_adversary_fetched"],
            "adopted_from_birth": CHALLENGE["adopted_from_birth"],
        },
        "review": {
            "engine": REVIEW["engine"],
            "engine_version": REVIEW["engine_version"],
            "pattern": REVIEW["pattern"],
            "unreviewable_output_served": REVIEW[
                "unreviewable_output_served"],
            "provenance_stripped": REVIEW["provenance_stripped"],
            "memory_cited_as_source": REVIEW[
                "memory_cited_as_source"],
            "author_reviews_own_output": REVIEW[
                "author_reviews_own_output"],
            "adopted_from_birth": REVIEW["adopted_from_birth"],
        },
        "disclosure": {
            "engine": DISCLOSURE["engine"],
            "engine_version": DISCLOSURE["engine_version"],
            "pattern": DISCLOSURE["pattern"],
            "undisclosed_draft_shipped": DISCLOSURE[
                "undisclosed_draft_shipped"],
            "stripped_disclosure": DISCLOSURE["stripped_disclosure"],
            "zero_error_rate_quoted": DISCLOSURE[
                "zero_error_rate_quoted"],
            "vendor_rate_as_estate_fact": DISCLOSURE[
                "vendor_rate_as_estate_fact"],
            "adopted_from_birth": DISCLOSURE["adopted_from_birth"],
        },
        "device": {
            "engine": DEVICE["engine"],
            "engine_version": DEVICE["engine_version"],
            "pattern": DEVICE["pattern"],
            "unprofiled_device_served": DEVICE[
                "unprofiled_device_served"],
            "tier_below_floor_served": DEVICE[
                "tier_below_floor_served"],
            "cloud_fallback": DEVICE["cloud_fallback"],
            "spec_sheet_as_benchmark": DEVICE[
                "spec_sheet_as_benchmark"],
            "adopted_from_birth": DEVICE["adopted_from_birth"],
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
    "LICENCE", "TIERS", "TIER_ORDER", "REGISTRY", "KINDS",
    "MedError", "MedRefusal",
    "CANNED_OUTPUTS", "CANNED_DIGEST", "CANNED_ARTIFACT", "LIVE_MANIFEST",
    "GROUNDING", "CANNED_GUIDELINE_SETS",
    "DERIVATION", "SCORE_FIXTURE",
    "IMGEVIDENCE", "IMAGE_FIXTURE",
    "TOOLCALLS", "TOOL_FIXTURE",
    "REASONING", "CDS_FIXTURE",
    "EVALUATION", "EVAL_FIXTURE", "eval_report",
    "DEPLOYMENT", "DEPLOYMENT_FIXTURE", "deployment_report",
    "DEVICE", "DEVICE_FIXTURE", "device_report",
    "DISCLOSURE", "DISCLOSURE_FIXTURE", "disclosure_report",
    "CHALLENGE", "CHALLENGE_FIXTURE", "challenge_report",
    "REVIEW", "REVIEW_FIXTURE", "review_report",
    "weights_present", "get_task", "check_tier", "register_artifacts",
    "canned_executor", "live_executor", "run_task", "rerun_and_verify",
    "census",
]
