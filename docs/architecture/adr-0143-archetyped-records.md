# ADR-0143: openEHR-style archetyped records — a record that fits no archetype is prose

## Status

Accepted — wave 72 (PJI T25 closure).

## Context

The Patient Journey Intelligence spec asks for archetyped
records (T25): clinical data must conform to ratified
archetypes with declared slots. The failure modes are the usual
ones: unknown slots are silently absorbed, missing required
slots are defaulted, or serialization order leaks into the
digest. Absence is not a value.

## Decision

`archegate@1.0.0` — the archetyped-record rail:

- **Archetypes are closed four-eyes data** (observation-bp,
  encounter-note) with declared slots and required flags.
  Unknown and unratified archetypes refuse, naming candidates.
- **Validation refuses NAMED.** Unknown slots refuse naming
  every offender ("prose is never absorbed"); missing required
  slots refuse naming them — optional slots stay optional.
- **Flattening is deterministic.** Canonical key order; the
  same record yields a byte-identical digest across input
  order — the checksum is the contract, or the drift is named.
- **VALID commits nothing.** Validation is data, not a
  side-effect.
- **Posture, stated:** `infers_slots`,
  `absorbs_unknown_slots`, `silent_defaults`, `auto_validates`,
  `non_deterministic_flatten`, `unratified_archetypes`,
  `overridden_counts` — all False.
- **Adopted from birth** by lakehouse's archetype-report.

## Consequences

Lakehouse records become replayable: validated against ratified
archetypes and flattened to a byte-stable digest. Live fidelity
against the published openEHR CKM catalog is stated unverified
(amber drill).
