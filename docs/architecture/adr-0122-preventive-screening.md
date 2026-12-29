# ADR-0122: prevgate preventive-membership screening rail

Status: accepted (wave 58)
Date: 2026-12-10

## Context

Preventive memberships (the SentinelX pattern: ~₦35k/yr screening
plans) sell schedules. A schedule you cannot enumerate is a wellness
poster: nobody can say who is due what when, and overdue screenings
die in quarterly averages. The rail names the schedules and the due
dates.

## Decisions

1. **Schedules are four-eyes closed data.** SCREENING_SCHEDULES is
   closed (bp-screen 12mo, cervical-screen 36mo, diabetes-screen
   12mo); every entry carries two named ratifiers; unknown schedules
   refuse naming candidates; unratified entries refuse; propose
   returns a DRAFT that never applies; self-ratification refuses.
2. **Months are DECLARED.** screening_status takes declared month
   indices; a backwards clock refuses — the clock is never
   rewritten; bools and prose refuse; the rail never reads a wall
   clock.
3. **A gap escalates naming months_overdue.** overdue > 0 sets
   escalated True with months_overdue — an event with a number,
   never averaged away.
4. **Eligibility is data.** Members below eligible_from_age return
   eligible False, never a guessed screen.
5. **Verification is four-eyes.** verify_status names reporter and
   auditor; self-audit refuses; overridden is always False.
6. **Live membership feeds are stated unverified.** Posture 7 false
   as data — fabricates_schedules, rewrites_due_dates,
   sells_member_data, auto_enrolls, verifies_without_four_eyes,
   hides_overdue, averages_away_gaps.
7. **Adopted from birth.** packages/panelcare's preventive_report
   computes THROUGH prevgate at call time.

## Refused alternatives

- **Auto-enrolment from marketing lists** — refused: auto_enrolls =
  False; membership is a consented act.
- **Wall-clock due dates** — refused: time is declared input.
- **Overdue averages in dashboards** — refused: a gap is an event
  with a number.

## Consequences

- prevgate@1.0.0 ships the rail; panelcare adopts it
  (preventive_report, DRAFT, commits=0).
- prevproof demo (8 drills, amber = live-membership-unverified) is
  the demo surface; board prevproof.html; README row 263.
