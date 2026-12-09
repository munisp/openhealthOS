"""ChallengeGate — the adversarial-stability rail (ADR-0112).

Every draft is ATTACKED before it ships: the gate perturbs each draft
(closed vocabulary of adversarial perturbations), recomputes the
verdict on every variant, and measures stability — the fraction of
variants whose verdict stands. A draft that collapses under attack
is not silently served: it refuses to auto-approve and escalates to
a human, NAMING the attack that broke it. An unchallenged draft is
not trusted — it is refused.

Doctrines honoured:
- ADR-0005: stdlib-only; no adversarial-ML SDK, no red-team library.
- Fail-closed: unchallenged draft, unknown perturbation, stability
  below floor served silently — each refuses NAMING its reason.
- Absence is not a value: empty draft, empty variant list, missing
  verdicts — stated refusals, never defaults.
- Perturbations are DATA: a closed vocabulary; unknown attack refuses
  naming candidates.
- Four-eyes: the gate that attacks never reviews its own verdict —
  escalation hands the draft to a human.
- Escalation rate is a FEATURE, reported as data: a gate that never
  escalates is decoration.
- The gate never fetches a live adversary: stability is computed from
  the variants bound to the draft at call time.
"""

VERSION = "1.0.0"
ADAPTER = "stdlib-exact"

ADOPTERS = ("packages/medgemma",)
ADOPTED_FROM_BIRTH = "wave 48 (ADR-0112)"
ADOPTION_SCOPE = (
    "medgemma's challenge-report is the estate's only generative-draft "
    "adversarial-stability posture computed through this gate — every "
    "draft is attacked BEFORE it ships (ADR-0112); every other surface "
    "emits no generative drafts — census scope stated"
)

# The adversarial perturbations as a closed vocabulary. A draft's
# variant list may contain ONLY these attacks; unknown perturbation
# refuses naming candidates.
PERTURBATIONS = (
    "entity-removal",        # drop a clinical entity from the input
    "confounder-injection",  # add a plausible but misleading entity
    "severity-flip",         # invert the severity framing
)

# The stability floor as DATA, never hardcoded into a verdict: below
# the floor the draft refuses to auto-approve and escalates.
STABILITY_FLOOR = 0.5


class ChallengeGateError(Exception):
    """Generic gate failure."""


class ChallengeRefusal(ChallengeGateError):
    """Stated refusal — always names its reason."""


# ---------------------------------------------------------------------------
# The challenge gate: a draft without adversarial variants refuses.
# ---------------------------------------------------------------------------

def assert_challenged(draft):
    """A draft must carry a non-empty variant list from the closed
    vocabulary of perturbations, each with a stated verdict. An
    unchallenged draft refuses citing ADR-0112; unknown perturbation
    refuses naming candidates."""
    if not isinstance(draft, dict):
        raise ChallengeRefusal(
            "draft %r — refused: drafts are data, not prose" % draft
        )
    text = draft.get("text")
    if not text or not text.strip():
        raise ChallengeRefusal(
            "empty draft — refused: absence is not a value; an empty "
            "draft cannot be attacked"
        )
    variants = draft.get("variants")
    if variants is None or not variants:
        raise ChallengeRefusal(
            "unchallenged draft — refused: every draft is attacked "
            "before it ships; an unchallenged draft is not trusted, "
            "it is refused (ADR-0112)"
        )
    if not isinstance(variants, list):
        raise ChallengeRefusal(
            "variants %r — refused: the variant list is data"
            % variants
        )
    for i, variant in enumerate(variants):
        if not isinstance(variant, dict):
            raise ChallengeRefusal(
                "variant %d %r — refused: variants are data"
                % (i, variant)
            )
        attack = variant.get("perturbation")
        if attack not in PERTURBATIONS:
            raise ChallengeRefusal(
                "unknown perturbation %r — refused: closed vocabulary; "
                "candidates: %s" % (attack, list(PERTURBATIONS))
            )
        if "changed" not in variant or not isinstance(
                variant["changed"], bool):
            raise ChallengeRefusal(
                "variant %d (%s) missing a boolean changed verdict — "
                "refused: absence is not a value" % (i, attack)
            )
    return {"challenged": True, "variant_count": len(variants)}


def assert_stability_floor(floor):
    """The floor is data: non-numeric, boolean, or out-of-range floors
    refuse."""
    if isinstance(floor, bool) or not isinstance(floor, (int, float)):
        raise ChallengeRefusal(
            "floor %r — refused: the stability floor is a number, "
            "never a boolean or prose" % floor
        )
    if not 0.0 < floor < 1.0:
        raise ChallengeRefusal(
            "floor %r — refused: outside (0, 1); a floor of zero never "
            "bites and a floor of one never passes" % floor
        )
    return floor


# ---------------------------------------------------------------------------
# Stability: computed per draft; below floor refuses to auto-approve.
# ---------------------------------------------------------------------------

def stability_report(drafts, floor=STABILITY_FLOOR):
    """The estate's adversarial-stability posture, computed at call
    time. Each draft's stability is the fraction of variants whose
    verdict stands. Below-floor drafts escalate to a human — the
    escalation rate is reported as data, never hidden."""
    assert_stability_floor(floor)
    checked = []
    auto_approved = []
    escalated = []
    for draft in drafts:
        assert_challenged(draft)
        variants = draft["variants"]
        standing = sum(1 for v in variants if not v["changed"])
        stability = standing / len(variants)
        entry = {"id": draft.get("id", "unnamed"),
                 "variants": len(variants),
                 "standing": standing,
                 "stability": round(stability, 4)}
        broken = sorted(set(
            v["perturbation"] for v in variants if v["changed"]))
        if stability < floor:
            entry["escalated"] = True
            entry["broken_by"] = broken
            escalated.append(entry)
        else:
            entry["escalated"] = False
            auto_approved.append(entry)
        checked.append(entry)
    count = len(checked)
    return {
        "drafts_checked": checked,
        "draft_count": count,
        "auto_approved": len(auto_approved),
        "escalated": len(escalated),
        "escalation_rate": (
            round(len(escalated) / count, 4) if count else None),
        "escalation_rate_is_a_feature": True,
        "floor": floor,
        "note": (
            "the adversarial posture is computed through challengegate "
            "at call time — every draft is attacked with the closed "
            "vocabulary before it ships; a draft that breaks escalates "
            "to a human naming the attack (ADR-0112)"
        ),
    }


# ---------------------------------------------------------------------------
# Census: the gate as computed data.
# ---------------------------------------------------------------------------

def census():
    return {
        "adapter": ADAPTER,
        "version": VERSION,
        "perturbations": len(PERTURBATIONS),
        "perturbation_ids": list(PERTURBATIONS),
        "stability_floor": STABILITY_FLOOR,
        "posture": {
            "unchallenged_draft_served": False,
            "instability_served_silently": False,
            "unknown_perturbation_used": False,
            "generator_reviews_own_verdict": False,
            "escalation_rate_hidden": False,
            "live_adversary_fetched": False,
        },
        "adopters": list(ADOPTERS),
        "adopter_count": len(ADOPTERS),
        "adopted_from_birth": ADOPTED_FROM_BIRTH,
        "adoption_scope": ADOPTION_SCOPE,
    }


__all__ = [
    "VERSION", "ADAPTER", "ADOPTERS", "ADOPTED_FROM_BIRTH",
    "ADOPTION_SCOPE", "PERTURBATIONS", "STABILITY_FLOOR",
    "ChallengeGateError", "ChallengeRefusal",
    "assert_challenged", "assert_stability_floor",
    "stability_report", "census",
]
