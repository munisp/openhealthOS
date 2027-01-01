# ADR-0152: OMOP concept-hierarchy depth — ancestor closures computed, never inferred

## Status

Accepted — wave 73 (PJI T19 depth closure, Tier 2).

## Context

ADR-0144 pinned the projection vocabulary but left T19 depth
P2: rollup of projected rows to ancestor concepts (e.g. type
2 diabetes → diabetes mellitus) for research-grade queries.
The failure modes are the usual ones: ancestry is inferred
from names, cycles or orphans in the hierarchy go undetected,
and rollups drift with input order.

## Decision

`omopgate@1.1.0` — hierarchy depth on the projection rail:

- **The concept hierarchy is closed four-eyes data**
  (6 concepts, ratified ancestor edges). Unknown concepts
  refuse NAMED — absence is not a value.
- **Ancestor closures are computed** from ratified edges;
  cycles and dangling edges refuse as named hierarchy drift —
  the registry is malformed, never walked silently.
- **Rollup is deterministic.** Every projected row rolls to
  its first ancestor; rows sort canonically and the rollup
  digest is byte-identical across input order — the checksum
  is the contract.
- **Projection behavior is unchanged** (ADR-0144 stands);
  posture unchanged, all False.
- **Adopted (extended)** by datasetforge's
  omop-projection-report, which now carries the hierarchy
  rollup and an unknown-concept refusal.

## Consequences

T19 is closed at the stated depth: single-level ancestor
rollup over a ratified hierarchy. Deeper multi-level
stratification and live Athena vocabulary diffs remain
external — stated, never claimed (amber drill unchanged).
