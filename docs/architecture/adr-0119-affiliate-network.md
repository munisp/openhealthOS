# ADR-0119: affilgate affiliate diagnostics network rail

Status: accepted (wave 55)
Date: 2026-12-10

## Context

Hub-and-spoke diagnostics aggregation (the MDaaS pattern: referral
clinics send samples to a hub lab) needs a NAMED network. A network
you cannot enumerate is a referral rumour: nobody can say which
clinics may refer, to which hub, under what turnaround SLA, ratified
by whom. Without a rail, spokes bill against unverified networks and
SLA breaches vanish into averages.

## Decisions

1. **The registry is four-eyes closed data.** AFFILIATES is closed
   (1 hub, 2 spokes); every entry carries two named ratifiers;
   unknown clinics refuse naming candidates (absence is not a value);
   unratified entries refuse; propose returns a DRAFT that never
   applies; self-ratification refuses — four eyes, not two.
2. **Only a spoke refers up.** register_referral refuses hub-to-spoke
   and same-level edges; the aggregation edge is data.
3. **The SLA is data.** SLA_HOURS = 48.0; verify_turnaround computes
   against declared timestamps; a breach ESCALATES naming
   delta_hours; overridden is always False; self-audit refuses.
4. **Registrations are DRAFT, never commits.** commit=True refuses —
   a live referral is a clinical act with a patient, not a
   computation.
5. **The live network is stated unverified.** The live adapter
   refuses live-network-unverified; never a silent fallback.
6. **Posture 7 false as data** — fabricates_affiliates,
   verifies_without_four_eyes, silent_sla_breach, bills_unverified,
   auto_accredits, shares_phi, sells_referral_data.
7. **Adopted from birth.** packages/referral's network_report
   computes THROUGH affilgate at call time — a seam unadopted by its
   own estate is decoration.

## Refused alternatives

- **Free-text network membership** — refused: an unenumerated
  network is a rumour.
- **Auto-accreditation of spokes** — refused: accreditation is a
  four-eyes act, never a cron.
- **Silent SLA averaging** — refused: a breach is an event with a
  number, never a mean.

## Consequences

- affilgate@1.0.0 ships the rail; referral adopts it
  (network_report, DRAFT, commits=0).
- affilproof demo (8 drills, amber = live-network-unverified) is the
  demo surface; board affilproof.html; README row 260.
