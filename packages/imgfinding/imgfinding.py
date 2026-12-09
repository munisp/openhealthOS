"""ImgFinding — the clean-room image-finding evidence rail (ADR-0104).

MedGemma 2's multimodal headline (released 2026-12-03, HAI-DEF) is
interpreting medical images — chest X-rays, fundus photographs,
dermatoscopy, pathology slides — and emitting findings. This package
is the estate's answer to the question that capability raises: "what
IS an LLM image finding?"

The estate's answer: an image finding is a DRAFT coded observation
bound byte-exactly to its source image. The image is the evidence;
the finding is a proposal. A finding unbound to evidence is not a
finding.

Doctrines honoured:
- ADR-0005: stdlib-only Python. Binding a finding to evidence is a
  sha256 over supplied bytes plus a closed-vocabulary check — no
  imaging library is needed to BIND a finding, only to mint one. The
  model proposes; this rail binds.
- THE FINDING IS A PROOF OBLIGATION: every finding pins
  source_sha256 — the digest of the source image bytes supplied by
  the operator. verify_binding recomputes the digest over the
  supplied bytes; a fabricated binding (the telltale hallucination)
  REFUSES and names the image reference. The checksum is the
  contract.
- DRAFT IS NOT A DIAGNOSIS (DRAFT_IS_DIAGNOSIS=False): a proposed
  finding never leaves the estate. export_findings refuses any
  finding that has not been ratified, naming its code. Four-eyes is
  enforced: the hand that proposes never ratifies.
- CONFIDENCE NEVER MINTED (CONFIDENCE_SCORED=False): the rail never
  emits a probability about itself. "87% confident of pneumothorax"
  is a number nobody can audit. confidence_score() is a stated
  refusal — the clinician's evidence is the pinned image, not a
  score.
- SUPPLIED, NEVER FETCHED (FETCHES_IMAGES=False): source bytes are
  declared data supplied by the operator. The rail never browses a
  PACS, never retrieves ad hoc, never invents an image.
  fetch_image() is a stated refusal.
- CODE IS DECLARED, NEVER FREEFORM: findings use a closed FINDING_CODES
  vocabulary bound to declared modalities; an unknown code refuses
  naming candidates, and a code/modality mismatch refuses naming both
  — a fundus code on a chest X-ray is refused, not re-interpreted.
- LATERALITY DECLARED, NEVER GUESSED (LATERALITY_GUESSED=False): the
  caller must declare laterality explicitly; None refuses. "Left vs
  right" silently defaulted is the classic imaging wrong-side error.
- ABSENCE IS NOT A VALUE: a finding with no source digest refuses; an
  empty source image refuses (absence is not evidence); an empty
  findings list exports as a stated empty, never a crash.
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "medsiglip"))

import medsiglip  # noqa: E402
from inferlock import ArtifactRegistry as _InferlockRegistry  # noqa: E402

__version__ = "1.1.0"

# ---------------------------------------------------------------------------
# Adapter declaration. There is nothing to approximate: binding is exact
# byte comparison over supplied bytes. No seed because no randomness.
# ---------------------------------------------------------------------------

ADAPTER = "stdlib-exact"

DRAFT_IS_DIAGNOSIS = False
CONFIDENCE_SCORED = False
UNBOUND_FINDING = False
FETCHES_IMAGES = False
LATERALITY_GUESSED = False

_HEX = frozenset("0123456789abcdef")

# Closed vocabulary: six finding codes across four modalities, each
# bound to its declared modality at minting. A code that outgrows the
# vocabulary is not a finding — it refuses naming candidates.
FINDING_CODES = {
    "cxr-consolidation": {"modality": "chest-xray",
                          "display": "Air-space consolidation"},
    "cxr-pleural-effusion": {"modality": "chest-xray",
                             "display": "Pleural effusion"},
    "cxr-pneumothorax": {"modality": "chest-xray",
                         "display": "Pneumothorax"},
    "fundus-diabetic-retinopathy": {"modality": "fundus",
                                    "display": "Diabetic retinopathy"},
    "derm-melanocytic-lesion": {"modality": "derm",
                                "display": "Melanocytic lesion"},
    "path-tumor-region": {"modality": "pathology",
                          "display": "Tumor region"},
}

MODALITIES = ("chest-xray", "derm", "fundus", "pathology")

LATERALITIES = ("bilateral", "left", "not-applicable", "right")

# Adoption census as data: the estate's clinical-AI port adopted the
# rail from its birth (wave 40, ADR-0104). Scope stated: dicomport
# binds imaging METADATA, not findings; mjepa encodes embeddings, not
# findings — neither is a candidate.
ADOPTERS = ("packages/medgemma",)
ADOPTED_FROM_BIRTH = "wave 40 (ADR-0104)"
ADOPTION_SCOPE = (
    "medgemma image-finding-draft is the estate's only LLM task that "
    "emits image findings; dicomport binds imaging metadata, mjepa "
    "encodes embeddings — neither emits findings — census scope stated"
)


class ImgError(Exception):
    """Generic rail failure."""


class ImgRefusal(ImgError):
    """Stated refusal — always names its reason."""


def _canon(obj):
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def _check_digest(digest, what):
    if (
        not isinstance(digest, str)
        or len(digest) != 64
        or any(c not in _HEX for c in digest)
    ):
        raise ImgRefusal(
            "%s is not a canonical sha256 digest — refused: the checksum "
            "is the contract (64 lowercase hex chars)" % what
        )


# ---------------------------------------------------------------------------
# Source images: declared modality, pinned bytes. The rail never decodes
# pixels — pixels are evidence, and the model proposes; the rail binds.
# ---------------------------------------------------------------------------

def digest_bytes(data):
    """sha256 of supplied source bytes."""
    if not isinstance(data, (bytes, bytearray)):
        raise ImgRefusal("source bytes must be bytes — refused")
    return hashlib.sha256(bytes(data)).hexdigest()


def make_source_image(image_ref, data, *, modality):
    """Declare a source image. Bytes are pinned by sha256; the digest is
    the identity findings bind against. Modality is declared, never
    sniffed — an unknown modality refuses naming candidates. Empty
    bytes refuse — absence is not evidence."""
    if not isinstance(image_ref, str) or not image_ref:
        raise ImgRefusal(
            "image reference absent — refused: absence is not a value")
    if modality not in MODALITIES:
        raise ImgRefusal(
            "modality %r is not declared — refused: modality is "
            "declared, never sniffed; candidates: %s"
            % (modality, sorted(MODALITIES))
        )
    if not isinstance(data, (bytes, bytearray)) or not data:
        raise ImgRefusal(
            "source %r has no bytes — refused: absence is not evidence; "
            "an empty image binds nothing" % image_ref
        )
    return {
        "image_ref": image_ref,
        "sha256": digest_bytes(data),
        "modality": modality,
        "byte_len": len(data),
    }


# ---------------------------------------------------------------------------
# Findings: minting (propose), ratification (four-eyes), and binding
# verification. The model proposes; the rail binds; no draft ever
# leaves the estate.
# ---------------------------------------------------------------------------

def propose_finding(source, code, *, proposer, laterality):
    """Mint a DRAFT finding bound to a declared source image. The code
    is closed-vocabulary and bound to its declared modality; laterality
    is declared, never guessed; the proposer is named."""
    if not isinstance(code, str) or code not in FINDING_CODES:
        raise ImgRefusal(
            "finding code %r is not declared — refused: code is "
            "declared, never freeform; candidates: %s"
            % (code, sorted(FINDING_CODES))
        )
    expected = FINDING_CODES[code]["modality"]
    if source["modality"] != expected:
        raise ImgRefusal(
            "finding code %r is a %s code but source %r is %s — "
            "refused: a code binds to its declared modality, never "
            "re-interprets" % (code, expected, source["image_ref"],
                               source["modality"])
        )
    if laterality is None or laterality not in LATERALITIES:
        raise ImgRefusal(
            "laterality %r is not declared — refused: laterality is "
            "declared, never guessed; candidates: %s"
            % (laterality, sorted(LATERALITIES))
        )
    if not isinstance(proposer, str) or not proposer:
        raise ImgRefusal(
            "proposer absent — refused: absence is not a value; a "
            "finding names the hand that proposed it"
        )
    finding = {
        "code": code,
        "display": FINDING_CODES[code]["display"],
        "modality": source["modality"],
        "laterality": laterality,
        "source_ref": source["image_ref"],
        "source_sha256": source["sha256"],
        "status": "proposed",
        "proposed_by": proposer,
    }
    finding["finding_id"] = _canon(
        {k: finding[k] for k in ("code", "source_ref", "laterality")}
    )
    return finding


def ratify_finding(finding, *, approver):
    """Ratify a proposed finding. Four-eyes is enforced: the hand that
    proposes never ratifies. Ratification returns a new finding — the
    proposal is immutable."""
    if finding["status"] != "proposed":
        raise ImgRefusal(
            "finding %r has status %r — refused: only a proposal can "
            "be ratified" % (finding["finding_id"], finding["status"])
        )
    if approver == finding["proposed_by"]:
        raise ImgRefusal(
            "approver %r proposed this finding — refused: the hand "
            "that proposes never ratifies" % approver
        )
    if not isinstance(approver, str) or not approver:
        raise ImgRefusal(
            "approver absent — refused: absence is not a value")
    out = dict(finding)
    out["status"] = "ratified"
    out["ratified_by"] = approver
    return out


def verify_binding(finding, data):
    """Verify the finding's pinned digest against supplied source bytes.
    A fabricated binding refuses and names the image reference — the
    checksum is the contract."""
    _check_digest(finding.get("source_sha256"), "finding source_sha256")
    actual = digest_bytes(data)
    if actual != finding["source_sha256"]:
        raise ImgRefusal(
            "binding mismatch on %r — refused: finding pins digest "
            "%s… but supplied bytes hash %s… — a fabricated binding is "
            "a forgery, and the checksum is the contract"
            % (finding["source_ref"], finding["source_sha256"][:12],
               actual[:12])
        )
    return {
        "finding_id": finding["finding_id"],
        "source_ref": finding["source_ref"],
        "source_sha256": finding["source_sha256"],
        "binding": "verified",
        "byte_len": len(data),
    }


def export_findings(findings):
    """Export RATIFIED findings only. A proposed finding refuses,
    naming its code — draft is not a diagnosis, and no draft ever
    leaves the estate. An empty list exports as a stated empty."""
    if not findings:
        return {"count": 0, "findings": [], "empty": True}
    out = []
    for f in findings:
        if f["status"] != "ratified":
            raise ImgRefusal(
                "finding %r (%s) has status %r — refused: draft is not "
                "a diagnosis; ratify four-eyes before export"
                % (f["finding_id"], f["code"], f["status"])
            )
        out.append(f)
    out.sort(key=lambda f: (f["source_ref"], f["code"]))
    return {"count": len(out), "findings": out, "empty": False}


# ---------------------------------------------------------------------------
# Stated refusals. The rail binds findings; it never mints confidence,
# never fetches an image, never pretends absence.
# ---------------------------------------------------------------------------

def confidence_score(finding):
    raise ImgRefusal(
        "confidence refused — the rail never mints a probability about "
        "itself: the clinician's evidence is the pinned image, not a "
        "score the rail invents (CONFIDENCE_SCORED=False)"
    )


def fetch_image(image_ref):
    raise ImgRefusal(
        "fetch refused — source images are SUPPLIED, never fetched: "
        "the rail never browses a PACS, never retrieves ad hoc, never "
        "invents an image (FETCHES_IMAGES=False)"
    )


# ---------------------------------------------------------------------------
# Prescreen adoption (ADR-0113, wave 49): zero-shot pre-screening computes
# THROUGH medsiglip — the rail runs the screen, imgfinding mints the
# finding. A screen POSITIVE is a draft pre-screen, never a diagnosis; the
# finding still mints through propose/ratify. The fixture pins one canned
# screen per task; the report is computed at call time, never replayed.
# ---------------------------------------------------------------------------

PRESCREEN = {
    "engine": "medsiglip",
    "engine_version": medsiglip.__version__,
    "pattern": "zero-shot pre-screen (a screen above threshold is a draft "
               "pre-screen, never a diagnosis)",
    "posture": {
        "prescreen_is_diagnosis": False,
        "prescreen_mints_finding": False,
        "threshold_improvised": False,
        "live_encoder_fetched": False,
    },
    "adopted_from_birth": "wave 49 (ADR-0113)",
}

PRESCREEN_FIXTURE = {
    "cxr-zero-shot-screen": {"image_ref": "cxr-0117",
                             "threshold": medsiglip.SCREEN_THRESHOLD},
    "derm-zero-shot-screen": {"image_ref": "derm-0042",
                              "threshold": medsiglip.SCREEN_THRESHOLD},
}


def prescreen_report(provider=None):
    """Run every pinned fixture screen THROUGH medsiglip and report the
    computed verdicts. Positive screens name their label as draft
    pre-screens; no finding is minted here — the propose/ratify rail
    mints findings."""
    registry = _InferlockRegistry()
    medsiglip.register_artifacts(registry)
    screens = []
    for task, fixture in PRESCREEN_FIXTURE.items():
        out = medsiglip.run_task(
            task,
            {"image_ref": fixture["image_ref"],
             "threshold": fixture["threshold"]},
            registry,
            executed_at="2026-12-09T00:00:00Z",
        )
        screen = medsiglip.screen_verdict(
            medsiglip.CANNED_OUTPUTS[task]["scores"],
            fixture["threshold"],
        )
        screens.append({
            "task": task,
            "image_ref": fixture["image_ref"],
            "verdict": screen["verdict"],
            "label": screen.get("label"),
            "draft": True,
            "output_sha256": out["record"]["output_sha256"],
        })
    positive = [s for s in screens if s["verdict"] == "positive"]
    return {
        "engine": PRESCREEN["engine"],
        "engine_version": PRESCREEN["engine_version"],
        "screens": screens,
        "screen_count": len(screens),
        "positive_count": len(positive),
        "findings_minted": 0,
        "draft_only": True,
    }


# ---------------------------------------------------------------------------
# Census: posture and adoption as computed data.
# ---------------------------------------------------------------------------

def census():
    return {
        "adapter": ADAPTER,
        "version": "imgfinding@1.1.0",
        "codes": len(FINDING_CODES),
        "modalities": sorted(MODALITIES),
        "lateralities": sorted(LATERALITIES),
        "posture": {
            "draft_is_diagnosis": DRAFT_IS_DIAGNOSIS,
            "confidence_scored": CONFIDENCE_SCORED,
            "unbound_finding": UNBOUND_FINDING,
            "fetches_images": FETCHES_IMAGES,
            "laterality_guessed": LATERALITY_GUESSED,
        },
        "adopters": list(ADOPTERS),
        "adopter_count": len(ADOPTERS),
        "adopted_from_birth": ADOPTED_FROM_BIRTH,
        "adoption_scope": ADOPTION_SCOPE,
        "prescreen": {
            "engine": PRESCREEN["engine"],
            "engine_version": PRESCREEN["engine_version"],
            "pattern": PRESCREEN["pattern"],
            "posture": dict(PRESCREEN["posture"]),
            "fixture_tasks": sorted(PRESCREEN_FIXTURE),
        },
    }


__all__ = [
    "ADAPTER", "DRAFT_IS_DIAGNOSIS", "CONFIDENCE_SCORED",
    "UNBOUND_FINDING", "FETCHES_IMAGES", "LATERALITY_GUESSED",
    "FINDING_CODES", "MODALITIES", "LATERALITIES",
    "ADOPTERS", "ADOPTED_FROM_BIRTH", "ADOPTION_SCOPE",
    "ImgError", "ImgRefusal",
    "digest_bytes", "make_source_image", "propose_finding",
    "ratify_finding", "verify_binding", "export_findings",
    "confidence_score", "fetch_image",
    "PRESCREEN", "PRESCREEN_FIXTURE", "prescreen_report",
    "census",
]
