# ADR-0157: surface navigation governance (NavProof)

## Status
Accepted — wave 74.

## Context
The UI/UX estate grew to 200+ pages without governance rails for
accessibility, design tokens, channel parity, shell bundles,
navigation, and worst-case states.

## Decision
8 user surfaces as closed four-eyes data; reachability COMPUTED from the hub link set; orphan links refuse NAMED; unreachable routes NAMED; the hub is the one front door; live user navigation flows stated unverified; adopted from birth by proofindex surface-report.

## Posture (all False)
- `unregistered_surfaces`: False
- `silent_orphans`: False
- `dead_routes`: False
- `unratified_routes`: False
- `non_deterministic_audit`: False
- `prose_absorbed`: False
- `overridden_counts`: False

## Consequences
A world-class claim is now evidence: every surface carries computed
coverage, and every gap is NAMED rather than averaged.
