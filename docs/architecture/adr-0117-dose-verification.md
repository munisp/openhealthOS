# ADR-0117: dosegate dose-calculation verification rail

Status: accepted (wave 53)
Date: 2026-12-10

## Context

The estate's drug stack (drugkb, cdshooks, cpoe, emar, toxgate) checks
interactions, allergies, renal dosing, and toxicity — but has NO
dose-calculation verification rail. Paediatric and weight-based dosing
is where arithmetic errors kill: mg/kg multiplied wrong, a cap silently
truncated, a dose rounded UP to a convenient vial, a weight estimated
from a look. A dose you cannot recompute is a prescription rumour.
Three disciplines were missing: (1) the formulary itself was not
four-eyes closed data — a ghost entry could compute; (2) rounding and
caps were silent — the unrounded figure was discarded and a capped
dose looked identical to a precise one; (3) verification, where it
existed, could override the prescriber silently instead of escalating
a named delta.

## Decisions

1. **The formulary is four-eyes closed data.** Every entry carries
   two named ratifiers; an unknown drug refuses naming candidates
   (absence is not a value); an unratified entry refuses; propose
   returns a DRAFT that never applies; self-ratification refuses —
   four eyes, not two.
2. **Rounding is declared, never silent.** The rule is data
   ("down-never-up") returned on every dose alongside the unrounded
   figure and the round-to step; a round-up overshoots.
3. **Caps are data.** A capped dose is flagged capped=True with cap_mg
   returned; a silently truncated dose is malpractice.
4. **Adjustment is declared, never inferred.** A renal/hepatic
   adjustment is an operator-declared factor in (0,1], refused on
   prose/zero/>1 (an escalation is clinical, not arithmetic); the gate
   never infers renal function itself — stated amber, never faked.
5. **Weight is data, never a magic number.** Booleans and prose
   refuse, non-positive refuses (absence is not a value), above 500 kg
   refuses with a unit check. The gate never estimates weight.
6. **The gate verifies, never overrides.** verify_dose records
   agreement; disagreement ESCALATES naming delta_mg; overridden is
   always False; self-audit refuses — the prescriber never audits
   their own order. Prescribe, dispense, and weight-estimation are
   stated refusal entry points.
7. **Deterministic stdlib arithmetic (ADR-0005).** No external
   dosing-service dependency; a dose that changes between reads is not
   arithmetic — recompute is byte-identical.
8. **Adopted from birth.** medgemma@2.4.0's dose_report computes
   THROUGH dosegate at call time — a seam unadopted by its own estate
   is decoration.

## Refused alternatives

- **Open formulary lookup by free text** — refused: an unknown drug
  is a refusal naming candidates, never a nearest-match guess.
- **Silent cap truncation** — refused: capped is data; a truncated
  dose that looks precise is a defect wearing arithmetic.
- **Round to the convenient vial (up)** — refused: down, never up;
  the overshoot is a dosing error with a workflow.
- **The gate estimates the patient's weight** — refused: weight is
  measured data; an estimated weight is a fabricated patient.
- **Override-with-audit-trail** — refused: the gate never overrides;
  disagreement escalates naming the delta; overridden stays False.

## Consequences

- dosegate@1.0.0 ships the rail; medgemma@2.4.0 adopts it
  (dose_report).
- doseproof demo (8 drills, amber =
  adjustment-is-declared-never-inferred) is the demo surface; board
  doseproof.html; README row 258.
- Formulary growth lands only through propose+ratify four-eyes waves,
  never through a hand-edit of the closed registry.
