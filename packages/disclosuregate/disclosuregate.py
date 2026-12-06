"""DisclosureGate — the error-rate disclosure rail (ADR-0110).

R4.3: the vendor itself states a factual error rate (~15% on the prior
generation, published in Nature Medicine) — and the spec's requirement
is that deployments DISCLOSE the error posture, not bury it. An output
that omits the disclosure is not cleaner output — it is a refused one.
The disclosure travels with the draft; stripping it is the refusal
this gate exists to name.

Doctrines honoured:
- ADR-0005: stdlib-only; no compliance SDK, no document library.
- Fail-closed: undisclosed draft, stripped disclosure, error rate
  quoted as zero, unknown disclosure id — each refuses NAMING its
  reason.
- Absence is not a value: empty draft, empty disclosure id, missing
  rate — stated refusals, never defaults.
- The error rate is DATA with a status and a source: vendor-stated is
  not estate-measured; an estate-measured rate replaces it only
  through four-eyes evidence, never through silence.
- Disclosures are statements, not scores: the gate never computes a
  "safety score"; honesty is structural, not arithmetic.
"""

VERSION = "1.0.0"
ADAPTER = "stdlib-exact"

ADOPTERS = ("packages/medgemma",)
ADOPTED_FROM_BIRTH = "wave 46 (ADR-0110)"
ADOPTION_SCOPE = (
    "medgemma's disclosure-report is the estate's only LLM disclosure "
    "posture computed through this gate — disclosed error rates, the "
    "refusal of undisclosed drafts, and the status of every rate are "
    "data BEFORE any draft ships (ADR-0110); every other surface "
    "emits no generative drafts — census scope stated"
)

# The disclosed error posture as stated data (R4.3). Every rate carries
# a status — vendor-stated is not estate-measured, and an estate-
# measured rate replaces it only through four-eyes evidence.
ERROR_DISCLOSURES = [
    {"id": "factual-error-medgemma-1",
     "rate": 0.15,
     "claim": "MedGemma 1.x: ~15% factual error rate on physician "
              "review of generated text",
     "source": "nature-medicine-vendor-stated",
     "status": "vendor-stated-unverified",
     "applies_to": ("mobile-4b", "hub-27b")},
    {"id": "asr-wer-radiology",
     "rate": 0.10,
     "claim": "~1 word in 10 wrong on radiology-report dictation",
     "source": "vendor-model-card",
     "status": "vendor-stated-unverified",
     "applies_to": ("mobile-4b",)},
]

# Disclosure text that must travel with every draft. Verbatim, never
# paraphrased — a paraphrased disclosure is a stripped one.
DISCLOSURE_TEXT = (
    "Draft for clinician review. Generative output carries a "
    "vendor-stated factual error rate (~15% on the prior generation); "
    "every statement requires verification by a qualified clinician "
    "before use."
)


class DisclosureGateError(Exception):
    """Generic gate failure."""


class DisclosureRefusal(DisclosureGateError):
    """Stated refusal — always names its reason."""


# ---------------------------------------------------------------------------
# Disclosure registry: the rates are data. Unknown id refuses naming
# candidates.
# ---------------------------------------------------------------------------

def report_disclosure(disclosure_id):
    for d in ERROR_DISCLOSURES:
        if d["id"] == disclosure_id:
            return dict(d)
    raise DisclosureRefusal(
        "unknown disclosure %r — refused: closed fixture data; "
        "candidates: %s"
        % (disclosure_id, sorted(x["id"] for x in ERROR_DISCLOSURES))
    )


def disclosures_for_tier(tier):
    """The disclosures applying to a tier, sorted by id. Absence is
    stated, never silent: a tier with no disclosures is named."""
    found = [dict(d) for d in ERROR_DISCLOSURES
             if tier in d["applies_to"]]
    found.sort(key=lambda d: d["id"])
    return {"tier": tier, "disclosures": found,
            "count": len(found),
            "none": len(found) == 0}


# ---------------------------------------------------------------------------
# The disclosure gate: a draft without its disclosure refuses. A draft
# whose disclosure was stripped refuses. A draft quoting zero error
# refuses — absence is not a value.
# ---------------------------------------------------------------------------

def assert_disclosed(draft):
    """A draft must carry the verbatim disclosure text. Undisclosed
    refuses; a paraphrased disclosure is a stripped one and refuses."""
    if not isinstance(draft, dict):
        raise DisclosureRefusal(
            "draft %r — refused: drafts are data, not prose" % draft
        )
    text = draft.get("text")
    if not text or not text.strip():
        raise DisclosureRefusal(
            "empty draft — refused: absence is not a value; an empty "
            "draft discloses nothing"
        )
    disclosure = draft.get("disclosure")
    if disclosure is None:
        raise DisclosureRefusal(
            "undisclosed draft — refused: the disclosure travels with "
            "the draft; omitting it is not cleaner output, it is a "
            "violation (R4.3)"
        )
    if disclosure != DISCLOSURE_TEXT:
        raise DisclosureRefusal(
            "stripped disclosure — refused: the disclosure is "
            "verbatim; a paraphrased disclosure is a stripped one "
            "(R4.3)"
        )
    return {"disclosed": True, "disclosure": disclosure}


def assert_rate_never_zero(rate):
    """A quoted error rate of zero refuses — the estate never claims
    infallibility; absence is not a value."""
    if rate is None:
        raise DisclosureRefusal(
            "missing rate — refused: absence is not a value"
        )
    if isinstance(rate, bool) or not isinstance(rate, (int, float)):
        raise DisclosureRefusal(
            "rate %r — refused: a number, declared never guessed"
            % (rate,)
        )
    if rate <= 0:
        raise DisclosureRefusal(
            "zero error rate — refused: no generative system is "
            "infallible; quoting zero is a false posture (R4.3)"
        )
    if rate >= 1:
        raise DisclosureRefusal(
            "error rate %r >= 1 — refused: a rate is a fraction"
            % (rate,)
        )
    return {"rate": rate, "disclosed": True}


# ---------------------------------------------------------------------------
# Estate-measured replacement: a vendor-stated rate graduates to
# estate-measured only through four-eyes evidence.
# ---------------------------------------------------------------------------

def graduate_rate(disclosure_id, new_rate, *, evidence):
    """Replace a vendor-stated rate with an estate-measured one.
    Four-eyes: proposer and approver are different named hands."""
    d = report_disclosure(disclosure_id)
    assert_rate_never_zero(new_rate)
    if not evidence:
        raise DisclosureRefusal(
            "graduation without evidence — refused: a vendor-stated "
            "rate is replaced only by estate-measured evidence"
        )
    proposer = evidence.get("proposer")
    approver = evidence.get("approver")
    if not proposer or not approver:
        raise DisclosureRefusal(
            "unnamed evidence — refused: graduation names proposer "
            "and approver"
        )
    if proposer == approver:
        raise DisclosureRefusal(
            "self-ratified graduation — refused: four-eyes; the hand "
            "that proposes never ratifies"
        )
    out = dict(d)
    out["rate"] = new_rate
    out["status"] = "estate-measured"
    out["graduated_by"] = {"proposer": proposer, "approver": approver}
    return out


# ---------------------------------------------------------------------------
# Disclosure report: the posture, computed for a tier's drafts.
# ---------------------------------------------------------------------------

def disclosure_report(tier, drafts):
    listing = disclosures_for_tier(tier)
    checked = []
    for draft in drafts:
        assert_disclosed(draft)
        checked.append({"id": draft.get("id", "unnamed"),
                        "disclosed": True})
    return {
        "tier": tier,
        "disclosures": listing["disclosures"],
        "disclosure_count": listing["count"],
        "drafts_checked": checked,
        "draft_count": len(checked),
        "undisclosed": 0,
        "disclosure_text": DISCLOSURE_TEXT,
        "vendor_stated_rates": sum(
            1 for d in listing["disclosures"]
            if d["status"] == "vendor-stated-unverified"),
        "note": (
            "the disclosure posture is computed through "
            "disclosuregate at call time — rates are data with a "
            "status, undisclosed drafts refuse, and zero is never "
            "quoted (ADR-0110)"
        ),
    }


# ---------------------------------------------------------------------------
# Census: the gate as computed data.
# ---------------------------------------------------------------------------

def census():
    return {
        "adapter": ADAPTER,
        "version": VERSION,
        "disclosures": len(ERROR_DISCLOSURES),
        "disclosure_ids": sorted(d["id"] for d in ERROR_DISCLOSURES),
        "posture": {
            "undisclosed_draft_shipped": False,
            "stripped_disclosure": False,
            "zero_error_rate_quoted": False,
            "vendor_rate_as_estate_fact": False,
            "safety_score_computed": False,
            "self_ratified_graduation": False,
        },
        "adopters": list(ADOPTERS),
        "adopter_count": len(ADOPTERS),
        "adopted_from_birth": ADOPTED_FROM_BIRTH,
        "adoption_scope": ADOPTION_SCOPE,
    }


__all__ = [
    "VERSION", "ADAPTER", "ADOPTERS", "ADOPTED_FROM_BIRTH",
    "ADOPTION_SCOPE", "ERROR_DISCLOSURES", "DISCLOSURE_TEXT",
    "DisclosureGateError", "DisclosureRefusal",
    "report_disclosure", "disclosures_for_tier",
    "assert_disclosed", "assert_rate_never_zero", "graduate_rate",
    "disclosure_report", "census",
]
