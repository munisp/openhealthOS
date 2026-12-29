# ADR-0123: equipgate equipment provenance rail

Status: accepted (wave 59)
Date: 2026-12-10

## Context

Refurbished-equipment supply (the MDaaS origin business) lives and
dies on provenance. A device without provenance is a paperweight with
a price tag: counterfeits pass visual inspection, service histories
are rewritten before warranty claims, and uptime SLAs are averaged
into fiction.

## Decisions

1. **Models are four-eyes closed data.** EQUIPMENT is closed (3
   models); every entry carries two named ratifiers; unknown models
   refuse naming candidates; unratified entries refuse; propose
   returns a DRAFT that never applies; self-ratification refuses.
2. **A serial off the declared pattern is a COUNTERFEIT.**
   check_serial pins prefix and length per model; a failing serial
   refuses naming the contract — never a guess, never a shrug.
3. **Service history is a hash chain.** seal_history links each event
   to the previous digest; verify_history refuses naming the FIRST
   broken index — the checksum is the contract; history is appended,
   never edited.
4. **Uptime is DECLARED hours.** compute_uptime takes declared down
   and window hours; downtime exceeding the window refuses (the clock
   is never rewritten); a zero window refuses (absence is not a
   value); a breach escalates naming delta_pct, never averaged away.
5. **Verification is four-eyes.** verify_uptime names reporter and
   auditor; self-audit refuses; overridden is always False.
6. **Live telemetry is stated unverified.** Posture 7 false as data —
   fabricates_serials, rewrites_history, accepts_counterfeit,
   hides_downtime, sells_fleet_data, verifies_without_four_eyes,
   averages_away_uptime.
7. **Adopted from birth.** packages/cmms's provenance_report computes
   THROUGH equipgate at call time.

## Refused alternatives

- **Visual or document-based authenticity** — refused: a paper
  certificate is a photocopy with confidence.
- **Mutable service logs** — refused: history is a hash chain; an
  editable log is a rumour.
- **Fleet-average uptime** — refused: averages_away_uptime = False.

## Consequences

- equipgate@1.0.0 ships the rail; cmms adopts it
  (provenance_report, DRAFT, commits=0).
- equipproof demo (8 drills, amber = live-telemetry-unverified) is
  the demo surface; board equipproof.html; README row 264.
