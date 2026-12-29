# ADR-0121: occgate occupational-health mandate rail

Status: accepted (wave 57)
Date: 2026-12-10

## Context

Occupational health (food handlers, commercial drivers, pre-
employment panels) is a B2B revenue engine — but a fitness mandate
you cannot enumerate is a rumour, and a cohort report that names
individuals is a privacy incident. The rail names the mandates and
enforces aggregate privacy.

## Decisions

1. **Mandates are four-eyes closed data.** MANDATED_TESTS is closed
   (3 panels); every entry carries two named ratifiers; unknown
   mandates refuse naming candidates; unratified entries refuse;
   propose returns a DRAFT that never applies; self-ratification
   refuses.
2. **A cohort is an aggregate behind a k-floor.** K_FLOOR = 5; a
   cohort below the floor refuses — a small cohort is a re-
   identification attack, and absence is not a value (the rail never
   pads a thin cohort).
3. **Records are declared data.** A record without a declared fitness
   bool refuses; prose fitness refuses.
4. **Counts only.** cohort_census returns fit/unfit counts — the rail
   never names a worker.
5. **Verification is four-eyes.** verify_census names reporter and
   auditor; self-audit refuses; overridden is always False.
6. **Live employer registries are stated unverified.** Posture 7
   false as data — exposes_small_cohorts, rewrites_certificates,
   auto_clears_workers, sells_worker_data, fabricates_mandates,
   verifies_without_four_eyes, hides_noncompliance.
7. **Adopted from birth.** packages/ohsdk's cohort_report computes
   THROUGH occgate at call time.

## Refused alternatives

- **Per-worker cohort outputs** — refused: exposes_small_cohorts =
  False; a named worker in an aggregate is a breach.
- **Auto-clearance of workers** — refused: fitness is a clinical
  act, never a cron.
- **k-floor as a warning** — refused: a floor that warns is a floor
  that leaks.

## Consequences

- occgate@1.0.0 ships the rail; ohsdk adopts it (cohort_report,
  DRAFT, commits=0).
- occproof demo (8 drills, amber = live-registry-unverified) is the
  demo surface; board occproof.html; README row 262.
