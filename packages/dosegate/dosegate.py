"""dosegate.py — dose-calculation verification rail (ADR-0117).

The estate's drug stack computes weight-based doses in several places
(cpoe, emar, wardstock) and each site rounded a different way, capped a
different way, and nobody could answer "why 750mg?" without re-deriving
the arithmetic by hand. A dose you cannot recompute is a prescription
rumour. This package closes that, clean-room, stdlib only.

Doctrine:
  - the FORMULARY is four-eyes CLOSED DATA: every drug entry is
    ratified by two named ratifiers; an unratified drug refuses —
    absence is not a value; self-ratification refuses — four eyes,
    not two
  - rounding is DECLARED, never silent: the returned dose carries the
    unrounded value, the round-to step, and the rule (down, never up —
    a round-up overshoots) as data
  - caps are DATA: the maximum is part of the formulary entry; a
    capped dose is flagged capped=True, never silently truncated
  - the gate VERIFIES, never prescribes: verify_dose recomputes from
    the same data and names the delta; disagreement ESCALATES; the
    gate never overrides the prescriber's order — it audits it
  - the gate never estimates weight: the patient's kg is clinical
    input data; estimate_weight is a stated refusal entry point
  - renal/hepatic adjustment is a DECLARED FACTOR as data, applied
    explicitly; an undeclared adjustment is malpractice
"""

from __future__ import annotations

__version__ = "1.0.0"
VERSION = "dosegate@1.0.0"


class DoseError(Exception):
    """A stated refusal. Raised, never silently defaulted."""


# ------------------------------------------------ formulary as closed data

FORMULARY = {
    "paracetamol": {
        "mg_per_kg": 15.0,
        "max_mg": 1000.0,
        "round_to": 5.0,
        "route": "oral",
        "ratified_by": ("dr-amina", "pharm-tobi"),
        "note": ("analgesic/antipyretic; 15 mg/kg per dose, q4-6h; "
                 "max 1 g per dose (60 mg/kg/day ceiling stated in "
                 "order comments, out of scope here)"),
    },
    "amoxicillin": {
        "mg_per_kg": 50.0,
        "max_mg": 1000.0,
        "round_to": 25.0,
        "route": "oral",
        "ratified_by": ("dr-amina", "pharm-tobi"),
        "note": ("50 mg/kg/day is the daily figure; this rail computes "
                 "per-dose inputs only — frequency is the order, not "
                 "the arithmetic"),
    },
    "ceftriaxone": {
        "mg_per_kg": 75.0,
        "max_mg": 2000.0,
        "round_to": 50.0,
        "route": "iv",
        "ratified_by": ("dr-amina", "pharm-tobi"),
        "note": ("severe-infection range 50-75 mg/kg; capped at 2 g"),
    },
}


def get_drug(name, formulary=None):
    f = FORMULARY if formulary is None else formulary
    entry = f.get(name)
    if entry is None:
        raise DoseError(f"unknown drug: {name} (candidates: "
                        f"{sorted(f)}) — absence is not a value")
    if not entry.get("ratified_by") or len(entry["ratified_by"]) < 2:
        raise DoseError(f"drug {name} is unratified — four eyes, "
                        "not two; an unratified entry never computes")
    return entry


# ------------------------------------------------ four-eyes ratification

def propose_drug(name, entry, *, proposer, formulary=None):
    """Propose a formulary entry as DRAFT — never applies."""
    f = FORMULARY if formulary is None else formulary
    if not proposer:
        raise DoseError("a proposal without a proposer is a change "
                        "nobody owns")
    if name in f:
        raise DoseError(f"drug {name} already ratified; propose a "
                        "change, not a duplicate")
    required = ("mg_per_kg", "max_mg", "round_to", "route", "note")
    missing = [k for k in required if k not in entry]
    if missing:
        raise DoseError(f"draft entry for {name} misses {missing}; "
                        "absence is not a value")
    draft = dict(entry)
    draft.update({"name": name, "proposed_by": proposer,
                  "ratified_by": [], "draft": True})
    return draft


def ratify_drug(draft, *, ratifier, formulary=None):
    """Second pair of eyes ratifies a proposed entry. Self-ratify
    refuses; an unratified entry never computes."""
    f = FORMULARY if formulary is None else formulary
    if not ratifier:
        raise DoseError("a ratification without a ratifier is a "
                        "change nobody owns")
    if ratifier == draft.get("proposed_by"):
        raise DoseError("the proposer never ratifies their own "
                        "draft — four eyes, not two")
    entry = {k: draft[k] for k in
             ("mg_per_kg", "max_mg", "round_to", "route", "note")}
    entry["ratified_by"] = (draft["proposed_by"], ratifier)
    f[draft["name"]] = entry
    return entry


# ------------------------------------------------ posture as data

POSTURE = {
    "prescribes": False,
    "dispenses": False,
    "estimates_weight": False,
    "rounds_silently": False,
    "exceeds_max_silently": False,
    "adjusts_renally_without_factor": False,
    "guesses_formulary": False,
}

# Refusal entry points: the verb exists so the refusal is auditable.


def prescribe(*_args, **_kwargs):
    raise DoseError("a verification rail never prescribes — it "
                    "audits arithmetic, it does not own the order")


def dispense(*_args, **_kwargs):
    raise DoseError("a verification rail never dispenses")


def estimate_weight(*_args, **_kwargs):
    raise DoseError("the gate never estimates weight — the patient's "
                    "kg is clinical input data; a guessed weight is "
                    "a guessed dose")


# ------------------------------------------------ the calculation

def assert_patient_kg(kg):
    """The weight is data with a contract, never a magic number."""
    if isinstance(kg, bool):
        raise DoseError("a bool is not a weight")
    if not isinstance(kg, (int, float)):
        raise DoseError(f"prose is not a weight: {kg!r}")
    if kg <= 0:
        raise DoseError("a non-positive weight is not a patient; "
                        "absence is not a value")
    if kg > 500:
        raise DoseError("a weight above 500 kg is not a patient — "
                        "check the unit, stated")
    return True


def calc_dose(kg, drug, *, adjustment_factor=1.0, formulary=None):
    """Compute a weight-based dose. Every step is returned as data:
    unrounded mg, cap flag, rounding rule, adjustment factor.

    Rounding is DOWN to the nearest multiple of the formulary's
    round_to step — declared, never silent; a round-up overshoots.
    """
    assert_patient_kg(kg)
    entry = get_drug(drug, formulary)
    if isinstance(adjustment_factor, bool) or not isinstance(
            adjustment_factor, (int, float)):
        raise DoseError(f"prose is not an adjustment factor: "
                        f"{adjustment_factor!r}")
    if adjustment_factor <= 0 or adjustment_factor > 1:
        raise DoseError("an adjustment factor outside (0, 1] is not "
                        "a renal reduction — that is an escalation, "
                        "and escalations are clinical, not arithmetic")
    mg_per_kg = entry["mg_per_kg"]
    unrounded = kg * mg_per_kg * adjustment_factor
    capped = unrounded > entry["max_mg"]
    capped_value = entry["max_mg"] if capped else unrounded
    step = entry["round_to"]
    rounded = (int(capped_value // step)) * step
    return {
        "drug": drug,
        "kg": kg,
        "mg_per_kg": mg_per_kg,
        "adjustment_factor": adjustment_factor,
        "adjustment_declared": adjustment_factor != 1.0,
        "unrounded_mg": round(unrounded, 4),
        "cap_mg": entry["max_mg"],
        "capped": capped,
        "round_to": step,
        "rounding_rule": "down-never-up",
        "dose_mg": rounded,
        "route": entry["route"],
        "ratified_by": list(entry["ratified_by"]),
    }


# ------------------------------------------------ verification

def verify_dose(kg, drug, expected_mg, *, adjustment_factor=1.0,
                formulary=None, prescriber_id=None, auditor_id=None):
    """Audit a prescriber's dose against the recomputed value.

    expected_mg: the prescriber's dose — the prescriber prescribes
    FIRST, the gate audits SECOND. Agreement is recorded; disagreement
    ESCALATES naming the delta. The gate never overrides the order.
    """
    if isinstance(expected_mg, bool) or not isinstance(
            expected_mg, (int, float)):
        raise DoseError(f"prose is not a dose: {expected_mg!r}")
    if expected_mg <= 0:
        raise DoseError("a non-positive expected dose is not an "
                        "order; absence is not a value")
    if not prescriber_id:
        raise DoseError("an audit without a prescriber id is a "
                        "review nobody owns")
    if not auditor_id:
        raise DoseError("an audit without an auditor id is a "
                        "review nobody owns")
    if auditor_id == prescriber_id:
        raise DoseError("the prescriber never audits their own "
                        "order — four eyes, not two")
    recomputed = calc_dose(kg, drug, adjustment_factor=adjustment_factor,
                           formulary=formulary)
    delta = round(expected_mg - recomputed["dose_mg"], 4)
    agrees = delta == 0
    return {
        "drug": drug,
        "kg": kg,
        "expected_mg": expected_mg,
        "recomputed_mg": recomputed["dose_mg"],
        "delta_mg": delta,
        "agrees": agrees,
        "escalated": not agrees,
        "overridden": False,
        "prescriber_id": prescriber_id,
        "auditor_id": auditor_id,
        "note": ("the gate never overrides the order; disagreement "
                 "escalates to the prescriber naming the delta"),
    }


# ------------------------------------------------ census as data

ADOPTERS = ("packages/medgemma",)
ADOPTED_FROM_BIRTH = "wave 53 (ADR-0117)"
ADOPTION_SCOPE = ("census scope stated: adopters are the estate's "
                  "clinical-AI port packages that compute through "
                  "dosegate; transport adapters under "
                  "packages/adapters are out of scope")


def census():
    return {
        "package": "dosegate",
        "version": __version__,
        "drugs": sorted(FORMULARY),
        "drug_count": len(FORMULARY),
        "rounding_rule": "down-never-up",
        "posture": dict(POSTURE),
        "adopters": list(ADOPTERS),
        "adopter_count": len(ADOPTERS),
        "adopted_from_birth": ADOPTED_FROM_BIRTH,
        "scope": ADOPTION_SCOPE,
    }


__all__ = [
    "VERSION", "DoseError", "FORMULARY", "get_drug", "propose_drug",
    "ratify_drug", "POSTURE", "prescribe", "dispense",
    "estimate_weight", "assert_patient_kg", "calc_dose", "verify_dose",
    "ADOPTERS", "ADOPTED_FROM_BIRTH", "ADOPTION_SCOPE", "census",
]
