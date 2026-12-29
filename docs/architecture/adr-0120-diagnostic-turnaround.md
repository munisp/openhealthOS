# ADR-0120: tatgate diagnostic turnaround rail

Status: accepted (wave 56)
Date: 2026-12-10

## Context

A diagnostic order has a clock: order, sample, result, report. A TAT
you cannot account for is a rumour — clinics promise turnaround they
never measure, and breaches die quietly in monthly averages. The rail
names the stage clock and its contracts.

## Decisions

1. **Contracts are four-eyes closed data.** TAT_CONTRACTS is closed
   (hiv-screen 1h, fbc 4h, cxr 24h); every entry carries two named
   ratifiers; unknown tests refuse naming candidates; unratified
   entries refuse; propose returns a DRAFT that never applies;
   self-ratification refuses.
2. **Timestamps are DECLARED.** compute_aging takes declared hours-
   since-order per stage; a stage travelling backwards refuses — the
   clock is never rewritten; prose and bools refuse; the rail never
   estimates time.
3. **Absence is not a value.** An order without an order timestamp
   refuses — the rail never assumes the clock started.
4. **A breach escalates naming delta_hours.** within_tat False sets
   escalated True with delta_hours — an event with a number, never
   averaged away.
5. **Verification is four-eyes.** verify_aging names reporter and
   auditor; self-audit refuses; overridden is always False.
6. **Live analyzer feeds are stated unverified.** Never a silent
   fallback; posture 7 false as data — requeues_silently,
   rewrites_clock, edits_timestamps, averages_away_breaches,
   auto_releases_criticals, estimates_tat, hides_aging.
7. **Adopted from birth.** packages/resultloop's tat_report computes
   THROUGH tatgate at call time.

## Refused alternatives

- **Wall-clock reads inside the rail** — refused: time is declared
  input; a hidden clock is an unverifiable computation.
- **TAT estimation from historical means** — refused: estimates_tat
  = False; a guess with decimals is still a guess.
- **Silent requeue of breached orders** — refused: a breach is an
  event, never a shuffle.

## Consequences

- tatgate@1.0.0 ships the rail; resultloop adopts it (tat_report,
  DRAFT, commits=0).
- tatproof demo (8 drills, amber = live-analyzer-unverified) is the
  demo surface; board tatproof.html; README row 261.
