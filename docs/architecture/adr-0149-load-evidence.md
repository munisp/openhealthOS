# ADR-0149: Load evidence with injected clock — a throughput claim without a replayable run is marketing

## Status

Accepted — wave 73 (premiere-platform gap closure, Tier 2).

## Context

The platform had micro-budgets (benchgate) but no load-tier
evidence: cohort replay at population scale, payload writes
under storm, mesh sync across a thousand CHWs. The failure
modes are the usual ones: benchmarks read ambient time,
sample counts drift, and misses get averaged into a mean that
hides the tail. A throughput claim without a replayable run
is marketing.

## Decision

`loadgate@1.0.0` — the load-evidence rail:

- **Profiles are closed four-eyes data** (cohort-replay-100k
  1000 eps/500ms, payload-write-10k 500 eps/250ms,
  mesh-sync-1k-chw 100 eps/1000ms; 3 samples each) with
  declared event counts, floors, and ceilings. Unknown and
  malformed profiles refuse, naming candidates.
- **fn and clock are injected callables.** Non-callable clock
  refuses — every sample is replayable.
- **Throughput is computed data.** eps = events / elapsed,
  stated per sample; p99 is the worst declared sample.
- **A miss escalates NAMED** — profile, floor, and observed
  in the escalation; a clean run reports `within_profile:
  true` with no escalation.
- **Posture, stated:** `ambient_clock`, `silent_miss`,
  `sample_drift`, `auto_passes`, `non_deterministic_run`,
  `unratified_profiles`, `overridden_counts` — all False.
- **Adopted from birth** by trialmatch's cohort-load-report.

## Consequences

Load claims become replayable evidence riding the same gate
machinery as every other rail. Live infrastructure variance
in low-resource deployments is stated unverified (amber
drill).
