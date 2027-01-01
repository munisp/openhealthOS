# ADR-0158: surface-state governance (StateProof)

## Status
Accepted — wave 74.

## Context
The UI/UX estate grew to 200+ pages without governance rails for
accessibility, design tokens, channel parity, shell bundles,
navigation, and worst-case states.

## Decision
4 states (loading/empty/error/offline) × 3 surfaces as closed four-eyes data; coverage COMPUTED; a missing state NAMED, never a blank panel; undeclared states refuse; live device-state coverage stated unverified; adopted from birth by xrelease surface-states-report.

## Posture (all False)
- `blank_panels`: False
- `silent_missing_states`: False
- `undeclared_states`: False
- `unratified_surfaces`: False
- `non_deterministic_audit`: False
- `prose_absorbed`: False
- `overridden_counts`: False

## Consequences
A world-class claim is now evidence: every surface carries computed
coverage, and every gap is NAMED rather than averaged.
