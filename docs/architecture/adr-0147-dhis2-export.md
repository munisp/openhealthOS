# ADR-0147: DHIS2 aggregate export as pinned registries — an unmapped indicator is named, never absorbed

## Status

Accepted — wave 73 (premiere-platform gap closure, Tier 1).

## Context

Ministries of health in the platform's target markets run
DHIS2 for aggregate reporting; a platform that cannot emit
standards-shaped dataValueSets is not deployable at country
scale. The failure modes are the usual ones: indicators are
silently dropped or guessed, reporting periods float
("latest"), and row order leaks into diffs. A ministry report
you cannot trace to a ratified indicator is a spreadsheet,
not data.

## Decision

`dhisgate@1.0.0` — the DHIS2 export rail:

- **Org units and data elements are closed four-eyes
  registries** (3 PHC units, 4 ANC/TB indicators → DHIS2
  uids). Unknown codes refuse, naming candidates.
- **Periods are pinned YYYYMM data.** "latest" and malformed
  periods refuse NAMED — a period is never prose.
- **Unmapped indicators refuse NAMED.** The export never
  absorbs what it cannot map; a bad count refuses typed.
- **The dataValueSet is deterministic.** Rows sort by
  (dataElement, orgUnit, period); reversed input yields a
  byte-identical export digest — the checksum is the contract.
- **Verification is four eyes** with `overridden: False`.
- **Posture, stated:** `absorbs_unmapped`, `floating_period`,
  `silent_drops`, `auto_aggregates`, `non_deterministic_export`,
  `unratified_units`, `overridden_counts` — all False.
- **Adopted from birth** by lakehouse's dhis2-export-report.

## Consequences

Monthly ANC/TB aggregates export ministry-shaped and
replayable. Live fidelity against a production DHIS2 server is
stated unverified (amber drill); the map to a full national
indicator dictionary is operational data, added by extending
the closed registries under four-eyes ratification.
