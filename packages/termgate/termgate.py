"""TermGate — the HAI-DEF terms-compliance and deployment-posture rail
(ADR-0108).

MedGemma 2's fine print is not a footer — it is a deployment contract.
The licence lets the licensor restrict use "remotely or otherwise" and
terminate if a build could position the licensor as a medical-device
maker; the vendor's own safety testing was mostly English; the small
model REGRESSED on three image modalities; and every published benchmark
number is vendor-computed. A deployment that cannot refuse is a
deployment that cannot comply.

Doctrines honoured:
- ADR-0005: stdlib-only; no terms SDK, no licence library.
- Fail-closed: terms unrecorded, untested language, ungated image
  switch, network in offline config, live listening, vendor claim
  cited as fact — each refuses NAMING its reason.
- Four-eyes: the hand that accepts the terms never witnesses itself;
  non-inferiority evidence is proposed and ratified by different hands.
- Absence is not a value: empty acceptor, empty witness, empty language
  list — stated refusals, never defaults.
- Vendor claims are DATA with a status, never estate facts: an
  independent evaluation gate (non-Google benchmark + non-Google
  baseline) stands before any clinical pilot.
"""

VERSION = "1.0.0"
ADAPTER = "stdlib-exact"

ADOPTERS = ("packages/medgemma",)
ADOPTED_FROM_BIRTH = "wave 44 (ADR-0108)"
ADOPTION_SCOPE = (
    "medgemma's deployment-report is the estate's only LLM deployment "
    "posture computed through this gate — terms acceptance, kill-switch, "
    "offline posture, language scope, and the image regression gate are "
    "data BEFORE any tier serves (ADR-0108); every other surface serves "
    "no external inference — census scope stated"
)

NOTICE = (
    "Not a medical device. Draft for clinician review — every output "
    "requires verification by a qualified clinician."
)

# The licence as stated data (R2.5, R4.5). remote_restrictable is True
# and pinned: the terms say the licensor may restrict use "remotely or
# otherwise" — a deployment that never rehearsed refusal is not
# compliant, it is lucky.
TERMS = {
    "name": "HAI-DEF",
    "full_name": "Health AI Developer Foundations terms",
    "version_required": "hai-def-2026-12",
    "remote_restrictable": True,
    "restriction_quote": "remotely or otherwise",
    "termination_trigger": (
        "a build that could cause the licensor to be regulated as a "
        "medical-device maker"
    ),
    "deletion_on_termination": "all copies of the weights are deleted",
    "positions_licensor_as_device_maker": False,
}

# R4.4: the vendor's safety testing was mostly English. Shipping a
# language the safety programme never tested is refused, not noted.
SAFETY_TESTED_LANGUAGES = ("en",)

# R4.2: the small model regressed on three image modalities and the
# vendor itself recommends retaining the older version for some image
# work. The retained tier is data, not a code branch.
REGRESSED_IMAGE_MODALITIES = ("chest-xray", "histopathology",
                              "dermatology")
RETAINED_IMAGE_TIER = "medgemma-1.x-image"

# R4.1: every published number is vendor-computed. Claims are DATA with
# a status — never estate facts, never repeated as facts.
VENDOR_CLAIMS = [
    {"id": "medical-math-e4b",
     "claim": "E4B medical math 37.9 -> 59.1 vs MedGemma 1.x",
     "source": "vendor-model-card",
     "status": "vendor-claim-unverified"},
    {"id": "grounded-qa-e4b",
     "claim": "E4B grounded QA 13.1 -> 94.8; base model already 85.2",
     "source": "vendor-model-card",
     "status": "vendor-claim-unverified"},
    {"id": "image-regression-e4b",
     "claim": "E4B scores LOWER than MedGemma 1.x on chest-xray, "
              "histopathology, dermatology",
     "source": "vendor-model-card",
     "status": "vendor-claim-unverified"},
    {"id": "asr-wer-e4b",
     "claim": "~1 word in 10 wrong on radiology-report dictation",
     "source": "vendor-model-card",
     "status": "vendor-claim-unverified"},
]

# The independent-evaluation gate (R4.1): both are required before any
# clinical pilot. A claim graduates from vendor-claim-unverified only
# through evidence, never through repetition.
INDEPENDENT_EVAL_REQUIRED = ("non-google-benchmark",
                             "non-google-baseline")


class TermGateError(Exception):
    """Generic gate failure."""


class TermRefusal(TermGateError):
    """Stated refusal — always names its reason."""


# ---------------------------------------------------------------------------
# Terms acceptance (R2.5): recorded, four-eyes, versioned. The ledger is
# injected data — the gate owns no hidden state.
# ---------------------------------------------------------------------------

def record_acceptance(ledger, accepted_by, *, witnessed_by,
                      terms_version, accepted_at):
    """Record that the operator accepted the HAI-DEF terms. Four-eyes:
    the hand that accepts never witnesses itself. Absence is not a
    value: empty fields refuse."""
    if not accepted_by or not accepted_by.strip():
        raise TermRefusal(
            "empty acceptor — refused: terms acceptance names a person"
        )
    if not witnessed_by or not witnessed_by.strip():
        raise TermRefusal(
            "empty witness — refused: acceptance is four-eyes"
        )
    if accepted_by == witnessed_by:
        raise TermRefusal(
            "self-witnessed acceptance — refused: the hand that accepts "
            "never witnesses itself (four-eyes)"
        )
    if terms_version != TERMS["version_required"]:
        raise TermRefusal(
            "terms version %r — refused: deployment requires %r; an "
            "acceptance of older terms is not an acceptance"
            % (terms_version, TERMS["version_required"])
        )
    if not accepted_at:
        raise TermRefusal(
            "empty timestamp — refused: acceptance records when"
        )
    if accepted_by in ledger:
        raise TermRefusal(
            "duplicate acceptance by %r — refused: acceptance is "
            "recorded once; re-acceptance is a new terms version"
            % accepted_by
        )
    entry = {
        "accepted_by": accepted_by,
        "witnessed_by": witnessed_by,
        "terms": TERMS["name"],
        "terms_version": terms_version,
        "accepted_at": accepted_at,
    }
    ledger[accepted_by] = entry
    return entry


def assert_serving_allowed(ledger):
    """No recorded acceptance, no serving. Terms unrecorded is a
    refusal, not a warning."""
    if not ledger:
        raise TermRefusal(
            "terms unrecorded — refused: HAI-DEF acceptance must be "
            "recorded (who, witnessed by whom, when) before any tier "
            "serves (R2.5)"
        )
    return True


# ---------------------------------------------------------------------------
# Kill-switch (R4.5): deactivation is a refusal path, not a log line.
# ---------------------------------------------------------------------------

def deactivate(deployment, *, reason, by):
    """Deactivate a deployment. The returned deployment refuses to
    serve; the reason and the hand are recorded."""
    if not reason or not reason.strip():
        raise TermRefusal(
            "deactivation without a reason — refused: the kill-switch "
            "names why"
        )
    out = dict(deployment)
    out["active"] = False
    out["deactivated_by"] = by
    out["deactivation_reason"] = reason
    return out


def serve(deployment):
    """A deactivated deployment refuses — the kill-switch is a refusal
    path, not a log line."""
    if not deployment.get("active", False):
        raise TermRefusal(
            "deployment deactivated — refused: %s (by %s); the "
            "kill-switch is a refusal path, not a log line (R4.5)"
            % (deployment.get("deactivation_reason", "no reason recorded"),
               deployment.get("deactivated_by", "unknown"))
        )
    return True


def deletion_procedure():
    """The documented deletion procedure (R4.5): on termination, all
    copies of the weights are deleted and the deletion is verified."""
    return [
        "enumerate every copy: weight files, artifact-registry entries, "
        "caches, backups",
        "delete each enumerated copy",
        "verify zero copies remain (digest census over storage)",
        "record the deletion four-eyes (executor + witness)",
    ]


# ---------------------------------------------------------------------------
# Offline posture (R2.2, R2.4): PHI never leaves; no network path exists
# in the offline configuration.
# ---------------------------------------------------------------------------

def assert_offline_posture(deployment):
    """The offline configuration carries no network path for PHI. A
    network call in the offline configuration refuses; PHI leaving the
    device refuses."""
    if deployment.get("phi_leaves_device", False):
        raise TermRefusal(
            "PHI leaves the device — refused: the offline configuration "
            "has no upload path for patient data (R2.4)"
        )
    if deployment.get("network_calls", 0) != 0:
        raise TermRefusal(
            "network call in offline configuration — refused: after "
            "model download no inference function requires a network "
            "(R2.2)"
        )
    if not deployment.get("offline", False):
        raise TermRefusal(
            "offline posture undeclared — refused: the small tier runs "
            "fully offline or it does not ship (R2.2)"
        )
    return True


# ---------------------------------------------------------------------------
# Language scope (R4.4): shipped languages are a subset of safety-tested
# languages. An untested language shipped refuses — language-specific
# safety testing is REQUIRED, not optional.
# ---------------------------------------------------------------------------

def check_language_scope(shipped, *, tested=None):
    if tested is None:
        tested = SAFETY_TESTED_LANGUAGES
    if not shipped:
        raise TermRefusal(
            "empty language scope — refused: absence is not a language"
        )
    untested = sorted(set(shipped) - set(tested))
    if untested:
        raise TermRefusal(
            "untested language shipped: %s — refused: vendor safety "
            "testing covered %s; language-specific safety and "
            "factual-accuracy testing is REQUIRED, not optional (R4.4)"
            % (untested, sorted(tested))
        )
    return {"shipped": sorted(shipped), "tested": sorted(tested),
            "scope": "subset"}


# ---------------------------------------------------------------------------
# Image regression gate (R4.2): the small model regressed on three image
# modalities. Image tasks on the regressed tier refuse unless routed to
# the retained older tier or backed by four-eyes non-inferiority
# evidence.
# ---------------------------------------------------------------------------

def image_task_gate(modality, tier_model, *, evidence=None):
    if modality in REGRESSED_IMAGE_MODALITIES and \
            tier_model == "medgemma-2-e4b":
        if evidence is None:
            raise TermRefusal(
                "image regression gate — refused: %s on %s regressed "
                "vs MedGemma 1.x (vendor-stated); route to %r or "
                "attach four-eyes non-inferiority evidence (R4.2)"
                % (modality, tier_model, RETAINED_IMAGE_TIER)
            )
        if evidence.get("proposer") == evidence.get("approver"):
            raise TermRefusal(
                "self-ratified non-inferiority evidence — refused: "
                "four-eyes; the hand that proposes never ratifies"
            )
        if not evidence.get("proposer") or not evidence.get("approver"):
            raise TermRefusal(
                "unnamed evidence — refused: non-inferiority evidence "
                "names proposer and approver"
            )
        return {"gate": "passed", "modality": modality,
                "tier_model": tier_model,
                "evidence": dict(evidence)}
    return {"gate": "retained-or-unaffected", "modality": modality,
            "tier_model": tier_model,
            "routed_to": (RETAINED_IMAGE_TIER
                          if modality in REGRESSED_IMAGE_MODALITIES
                          else tier_model)}


# ---------------------------------------------------------------------------
# Transcription scope (R3.4): recordings only. Live listening refuses.
# ---------------------------------------------------------------------------

def transcribe(mode):
    if mode == "live":
        raise TermRefusal(
            "live listening — refused: recordings only; transcription "
            "accepts pre-recorded audio, never a live feed (R3.4)"
        )
    if mode != "recording":
        raise TermRefusal(
            "unknown transcription mode %r — refused: closed vocabulary "
            "(recording)" % (mode,)
        )
    return {"mode": "recording", "live_listening": False}


# ---------------------------------------------------------------------------
# Vendor claims (R4.1): data with a status. A claim cited as fact
# refuses — independent evaluation gates the clinical pilot.
# ---------------------------------------------------------------------------

def report_claim(claim_id):
    for claim in VENDOR_CLAIMS:
        if claim["id"] == claim_id:
            return dict(claim)
    raise TermRefusal(
        "unknown vendor claim %r — refused: closed fixture data; "
        "candidates: %s"
        % (claim_id, sorted(c["id"] for c in VENDOR_CLAIMS))
    )


def cite_claim_as_fact(claim_id):
    claim = report_claim(claim_id)
    raise TermRefusal(
        "vendor claim cited as fact: %r — refused: status is %s; "
        "independent evaluation (%s) gates the clinical pilot (R4.1)"
        % (claim["id"], claim["status"],
           " + ".join(INDEPENDENT_EVAL_REQUIRED))
    )


# ---------------------------------------------------------------------------
# Deployment report: the posture, computed. Terms accepted, kill-switch
# armed, offline posture held, language scope inside the tested set,
# image tasks gated, notice attached.
# ---------------------------------------------------------------------------

def deployment_report(ledger, deployment):
    assert_serving_allowed(ledger)
    serve(deployment)
    offline_ok = assert_offline_posture(deployment)
    languages = check_language_scope(deployment.get("languages", []))
    gates = {}
    image_tier = deployment.get("image_tier_model",
                                deployment.get("tier_model", ""))
    for modality in REGRESSED_IMAGE_MODALITIES:
        try:
            gates[modality] = image_task_gate(modality, image_tier)
        except TermRefusal:
            gates[modality] = {"gate": "refused", "modality": modality}
    acceptances = sorted(ledger.values(),
                         key=lambda e: e["accepted_by"])
    return {
        "deployment": deployment.get("name", "unnamed"),
        "terms": TERMS["name"],
        "terms_version": TERMS["version_required"],
        "terms_accepted": True,
        "acceptances": acceptances,
        "active": True,
        "kill_switch": "armed",
        "remote_restrictable": TERMS["remote_restrictable"],
        "offline_posture": offline_ok,
        "languages": languages,
        "image_gates": gates,
        "image_gates_routed": sorted(
            g["routed_to"] for g in gates.values()
            if g.get("routed_to") == RETAINED_IMAGE_TIER),
        "notice": NOTICE,
        "positions_licensor_as_device_maker":
            TERMS["positions_licensor_as_device_maker"],
        "vendor_claims_unverified": len(VENDOR_CLAIMS),
        "independent_eval_required": list(INDEPENDENT_EVAL_REQUIRED),
        "deletion_procedure_steps": len(deletion_procedure()),
        "note": (
            "the posture is computed through termgate at call time — "
            "terms are data, the kill-switch is a refusal path, and "
            "every vendor claim carries its status (ADR-0108)"
        ),
    }


# ---------------------------------------------------------------------------
# Census: the gate as computed data.
# ---------------------------------------------------------------------------

def census():
    return {
        "adapter": ADAPTER,
        "version": VERSION,
        "terms": {"name": TERMS["name"],
                  "version_required": TERMS["version_required"],
                  "remote_restrictable": TERMS["remote_restrictable"]},
        "safety_tested_languages": sorted(SAFETY_TESTED_LANGUAGES),
        "regressed_image_modalities": sorted(REGRESSED_IMAGE_MODALITIES),
        "retained_image_tier": RETAINED_IMAGE_TIER,
        "vendor_claims": len(VENDOR_CLAIMS),
        "independent_eval_required": list(INDEPENDENT_EVAL_REQUIRED),
        "posture": {
            "terms_unrecorded_served": False,
            "phi_leaves_device": False,
            "network_in_offline": False,
            "untested_language_shipped": False,
            "ungated_image_switch": False,
            "live_listening": False,
            "positions_as_device": False,
            "vendor_claim_as_fact": False,
        },
        "adopters": list(ADOPTERS),
        "adopter_count": len(ADOPTERS),
        "adopted_from_birth": ADOPTED_FROM_BIRTH,
        "adoption_scope": ADOPTION_SCOPE,
    }


__all__ = [
    "VERSION", "ADAPTER", "ADOPTERS", "ADOPTED_FROM_BIRTH",
    "ADOPTION_SCOPE", "NOTICE", "TERMS", "SAFETY_TESTED_LANGUAGES",
    "REGRESSED_IMAGE_MODALITIES", "RETAINED_IMAGE_TIER",
    "VENDOR_CLAIMS", "INDEPENDENT_EVAL_REQUIRED",
    "TermGateError", "TermRefusal",
    "record_acceptance", "assert_serving_allowed",
    "deactivate", "serve", "deletion_procedure",
    "assert_offline_posture", "check_language_scope", "image_task_gate",
    "transcribe", "report_claim", "cite_claim_as_fact",
    "deployment_report", "census",
]
