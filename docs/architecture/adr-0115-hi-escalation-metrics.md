# ADR-0115: HI + escalation metrics in charteval

Status: accepted (wave 51)
Date: 2026-12-10

## Context

charteval@1.0.0 (ADR-0107) scores draft tasks with denominators — but
a quality score is not a safety number. Escalation is the dangerous
direction: a high-risk case the draft never escalated is the miss that
hurts people, and a low-risk case escalated is the alarm fatigue that
erodes trust. "Human impact" claims are routinely stated as bare
percentages — a rate without n is marketing; an impact claim without a
population is a percentage on a slide.

## Decisions

1. **The escalation floor is data, never hardcoded.** The severity
   scale is 0–4 and ESCALATION_FLOOR 3.0 sits strictly inside — zero
   never bites (nothing escalates) and the scale maximum never passes
   (everything escalates); both refuse, as do booleans and prose. A
   floor that drifts without a wave is decoration — the pinned floor
   approves, anything else refuses.

2. **A missed escalation is a number, never a footnote.**
   `escalation_metrics` names missed high-risk cases with ids and a
   denominator (missed_rate over high_n), counts unnecessary
   escalations with their denominator, and never hides either.

3. **A zero denominator states a null rate.** When high_n or
   escalated_n is zero the rate is None — stated, never a faked 0 or
   1. The empty set is stated, not scrubbed.

4. **Human impact is people over a pinned population.**
   `human_impact(caught, high_n, population)` projects the caught rate
   and carries the denominator on the record; a rate without n
   refuses; impact without a population refuses.

5. **Fail-closed severity and flags.** Severity must be a number on
   the declared scale; booleans and prose refuse. The escalated flag
   must be a boolean — "a vibe" refuses.

6. **Live audit stated, never faked.** Live escalation rates from real
   charts are unmeasured in the suite — stated amber, never faked
   green (ADR-0045: a claim the estate cannot recompute is a benchmark
   rumour).

7. **Adopted from birth (a seam unadopted by its own estate is
   decoration).** medgemma@2.2.0 adopts the metrics:
   `escalation_report()` computes THROUGH charteval at call time over
   a pinned fixture (one missed high-risk case, one unnecessary
   escalation, population 10,000) — byte-identical on recompute, and
   the census carries the escalation posture.

## Refused alternatives

- **A faked 0 or 1 on empty denominators** — refused; null rates are
  stated.
- **Hiding missed escalations behind an aggregate score** — refused;
  the miss is named with its id and denominator.
- **Hardcoding the floor** — refused; the floor is checked data.
- **Impact percentages without population** — refused; a percentage on
  a slide is not an impact number.
- **Bool-as-number severities or non-boolean escalation flags** —
  refused; the harness never coerces.
