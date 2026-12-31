# ADR-0129: Patient-journey intelligence — journeys are recomputed, never narrated

**Status:** Accepted — 2026-12-31 · **Wave:** 65 · **Ledger row:** 270

## Context

Every rail on this estate answers "how did this episode go?" — resultloop names
diagnostic TAT breaches, affilgate names referral SLAs, prevgate names screening
overdue months, pathways names variance per case. Nothing answered the question a
clinician, a program manager, or a ministry actually asks: **"how is this patient
doing across every episode — and where do patients like them fall off?"**

John Snow Labs' Patient Journey Intelligence direction (registry review, de-id,
longitudinal analytics) made the shape of the gap explicit: the platform had every
ingredient — episode rails, privacy substrate (pseudgate, dshiftgate, phiguard),
k-anonymity patterns (occgate) — but no rail that stitches declared events into a
per-patient longitudinal journey with journey analytics on top.

## Decision

Ship `journeygate@1.0.0` as a stdlib-only rail (ADR-0005) with these invariants:

- **Journey models are four-eyes closed data.** Three ratified models —
  `anc-pregnancy`, `tb-treatment`, `hiv-cascade` — each with a declared anchor,
  ordered milestones, and expected day offsets. Unknown models refuse naming
  candidates; unratified models refuse ("four eyes, not two").
- **Events are DECLARED, never guessed.** Each event is `{milestone, day}` — a day
  index, never a wall clock. Prose, bools, and empty lists refuse; an unknown
  milestone refuses naming the model's ratified milestones.
- **Order is checked, never rewritten.** A backward clock refuses naming the
  milestone and the exact delta ("anc-1 at day 4 is 6 days BEFORE booking at
  day 10"). Duplicate milestones refuse.
- **Drop-off is NAMED, never hidden.** Analytics name the first expected milestone
  never reached; a complete journey states the absence (`drop_off: None`).
- **Variance names delta_days** against the ratified model's expected offsets,
  computed from the declared anchor event.
- **A small cohort is a list of people, not a statistic.** `cohort_journey_report`
  refuses below the k-anonymity floor of 5 and emits counts only — no member named.
- **Proposals are DRAFT data that never applies**; self-ratify refuses; the
  registry is never mutated by process.
- **POSTURE 7 × False:** invents_events, rewrites_order, hides_drop_offs,
  reads_wall_clock, mixes_provenance, identifies_cohorts_below_floor,
  sells_journeys.
- Live EHR feeds are stated unverified (amber), never a silent fallback.

## Adoption

`panelcare.journey_report()` computes THROUGH journeygate from the rail's demo
wave — a seam unadopted by its own estate is decoration.

## Consequences

- `JourneyProof` demo: 8 drills [g×5, amber(live-ehr-feed-unverified), g×2],
  sha256-stamped payload at `apps/pwa/journeyproof.json`, screenshot-verified
  board.
- Reference journey models are Africa-relevant programs (ANC, TB, HIV cascade);
  the rail itself stays country-agnostic — registries are data.
