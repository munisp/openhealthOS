# ADR-0151: Operations evidence as computed coverage — a backup you have never restored is a rumor

## Status

Accepted — wave 73 (premiere-platform gap closure, Tier 3).

## Context

Premiere platforms install in a morning and recover in an
hour; "we have backups" is a rumor until a restore replays.
The failure modes are the usual ones: coverage is asserted,
required evidence kinds go missing silently, and restore
drills are narrated instead of replayed.

## Decision

`opsgate@1.0.0` — the operations-evidence rail:

- **Ops areas are closed four-eyes data** (backup-restore,
  airgap-install, tenant-onboard, upgrade-rollback) with
  required evidence kinds (restore-drill, checksum-manifest,
  runbook, smoke-test). Unknown areas refuse, naming
  candidates.
- **Coverage is computed.** An area missing a required kind
  REFUSES NAMED; undeclared kinds refuse NAMED — prose is
  never absorbed.
- **A restore drill replays.** An injected restorer replays
  the backup manifest and byte-compares digests; a mismatch
  is NAMED by backup, never averaged into a percentage.
  Non-callable restorers refuse — never ambient.
- **Posture, stated:** `asserts_coverage`,
  `untested_backups`, `silent_mismatch`, `auto_passes`,
  `non_deterministic_drill`, `unratified_areas`,
  `overridden_counts` — all False.
- **Adopted from birth** by shipgate's ops-evidence-report.

## Consequences

Backup-restore coverage and replay drills become gated
evidence riding the readiness rail. Live datacenter variance
is stated unverified (amber drill).
