# ADR-0150: Distribution floors as ratified device data — a breach is never shipped quietly

## Status

Accepted — wave 73 (premiere-platform gap closure, Tier 2).

## Context

In the platform's target market the app IS the product: a
build that busts the low-end device floor (2GB RAM, Android
10) is not a release, it is a recall. The failure modes are
the usual ones: size and cold-start regressions ship quietly,
floors drift informally, and one flagship device stands in
for the whole fleet.

## Decision

`distgate@1.0.0` — the distribution-floor rail:

- **Channels and floors are closed four-eyes data**
  (play-store, direct-apk, mdm-enterprise; low-end-android-10
  40MB/4000ms, mid-android-13 60MB/2500ms). Unknown codes
  refuse, naming candidates.
- **Assessment is a pure function of declared data.** A
  manifest's every metric is checked against the floor; a
  missing metric refuses NAMED — absence is not a value.
- **A breach refuses NAMED** — metric, observed value, and
  floor in the refusal; a 55MB build on a 40MB floor never
  ships quietly.
- **Floors distinguish.** The same build passes mid and
  fails low — the floor is a gate, not a blanket.
- **Posture, stated:** `ships_breach_quietly`,
  `infers_metrics`, `floor_drift`, `auto_approves`,
  `non_deterministic_assess`, `unratified_channels`,
  `overridden_counts` — all False.
- **Adopted from birth** by appmarket's distribution-report.

## Consequences

Release manifests carry verifiable floor evidence; store
review acceptance is external, stated unverified (amber
drill).
